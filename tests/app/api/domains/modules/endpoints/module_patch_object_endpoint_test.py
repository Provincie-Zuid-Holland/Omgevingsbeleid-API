import uuid
from typing import Any

import httpx2
import pytest
from httpx2 import Response
from pytest import FixtureRequest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tables.modules import ModuleObjectsTable, ModuleTable
from app.core.tables.objects import ObjectStaticsTable
from tests.assert_helpers import assert_same_datetime
from tests.conftest import Context
from tests.fixtures.internal.spec.modules import ModuleBeleidskeuzeSpec
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


async def _fetch_draft(session: AsyncSession, draft_uuid: uuid.UUID) -> ModuleObjectsTable:
    draft: ModuleObjectsTable | None = await session.get(ModuleObjectsTable, draft_uuid)
    assert draft
    return draft


async def test_patch_adds_a_new_draft_to_the_lineage(beheerder: httpx2.AsyncClient, ctx: Context):
    previous_draft: ModuleBeleidskeuzeSpec = ctx.f.find(
        Ref(ModuleBeleidskeuzeSpec, "mod_5_beleidskeuze_1_first_entry")
    ).spec
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))

    response: Response = await beheerder.patch(
        "/modules/5/object/beleidskeuze/1", json={"title": "Patched via module 5"}
    )

    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    assert set(body.keys()) == {"object_id", "id"}
    assert body["object_id"] == 1
    assert body["id"] != str(previous_draft.id)

    new_draft: ModuleObjectsTable = await _fetch_draft(ctx.session, uuid.UUID(body["id"]))
    assert new_draft.module_id == 5
    assert new_draft.code == previous_draft.code
    assert new_draft.adjust_on == previous_draft.id
    assert new_draft.title == "Patched via module 5"
    assert new_draft.modified_by_id == beheerder_uuid
    assert_same_datetime(new_draft.modified_date)

    all_drafts: list[ModuleObjectsTable] = list(
        await ctx.session.scalars(
            select(ModuleObjectsTable)
            .where(ModuleObjectsTable.module_id == 5)
            .where(ModuleObjectsTable.code == previous_draft.code)
        )
    )
    assert {draft.id for draft in all_drafts} == {
        previous_draft.id,
        new_draft.id,
    }


async def test_fields_left_out_are_copied_from_the_previous_draft(beheerder: httpx2.AsyncClient, ctx: Context):
    previous_draft: ModuleBeleidskeuzeSpec = ctx.f.find(
        Ref(ModuleBeleidskeuzeSpec, "mod_5_beleidskeuze_1_first_entry")
    ).spec

    response: Response = await beheerder.patch(
        "/modules/5/object/beleidskeuze/1", json={"title": "Only the title changes"}
    )

    assert response.status_code == 200, response.text
    new_draft: ModuleObjectsTable = await _fetch_draft(ctx.session, uuid.UUID(response.json()["id"]))
    assert new_draft.description == previous_draft.description
    assert new_draft.explanation == previous_draft.explanation
    assert new_draft.hierarchy_code == previous_draft.hierarchy_code
    assert_same_datetime(new_draft.start_validity, previous_draft.start_validity)
    assert_same_datetime(new_draft.created_date, previous_draft.created_date)
    assert new_draft.created_by_id == previous_draft.created_by_id


async def test_patch_accepts_a_list_field(beheerder: httpx2.AsyncClient, ctx: Context):
    response: Response = await beheerder.patch("/modules/5/object/beleidskeuze/1", json={"themas": ["natuur", "water"]})

    assert response.status_code == 200, response.text
    new_draft: ModuleObjectsTable = await _fetch_draft(ctx.session, uuid.UUID(response.json()["id"]))
    assert new_draft.themas == ["natuur", "water"]


@pytest.mark.parametrize(
    "fixture_key, lineage_id, expect_cached_title",
    [
        pytest.param("mod_5_beleidskeuze_1_first_entry", 1, False, id="lineage-with-live-version"),
        pytest.param("mod_5_beleidskeuze_510_first_entry", 510, True, id="lineage-only-in-module"),
    ],
)
async def test_title_is_cached_on_the_static_only_without_a_live_version(
    beheerder: httpx2.AsyncClient,
    ctx: Context,
    fixture_key: str,
    lineage_id: int,
    expect_cached_title: bool,
):
    draft: ModuleBeleidskeuzeSpec = ctx.f.find(Ref(ModuleBeleidskeuzeSpec, fixture_key)).spec
    new_title: str = "Title used for the cache check"

    object_static: ObjectStaticsTable | None = await ctx.session.get(ObjectStaticsTable, draft.code)
    assert object_static
    object_static.cached_title = "Title before the patch"
    await ctx.session.flush()

    response: Response = await beheerder.patch(
        f"/modules/5/object/beleidskeuze/{lineage_id}", json={"title": new_title}
    )

    assert response.status_code == 200, response.text
    await ctx.session.refresh(object_static)
    assert object_static.cached_title == (new_title if expect_cached_title else "Title before the patch")


async def test_hierarchy_code_can_be_changed(beheerder: httpx2.AsyncClient, ctx: Context):
    response: Response = await beheerder.patch(
        "/modules/5/object/beleidskeuze/1", json={"hierarchy_code": "beleidsdoel-2"}
    )

    assert response.status_code == 200, response.text
    new_draft: ModuleObjectsTable = await _fetch_draft(ctx.session, uuid.UUID(response.json()["id"]))
    assert new_draft.hierarchy_code == "beleidsdoel-2"


@pytest.mark.parametrize(
    "roles, expected_status",
    [
        pytest.param(
            ["Presterende provincie: waar overheidsinvesteringen onmisbaar zijn, zelf prestaties leveren."],
            200,
            id="valid-role",
        ),
        pytest.param(
            [
                "Presterende provincie: waar overheidsinvesteringen onmisbaar zijn, zelf prestaties leveren.",
                "Samenwerkende provincie: waar (meer) regie nodig is, netwerkend werken.",
            ],
            200,
            id="multiple-valid-roles",
        ),
        pytest.param(["not-a-real-role"], 422, id="invalid-role"),
    ],
)
async def test_roles_validation(beheerder: httpx2.AsyncClient, ctx: Context, roles: list[str], expected_status: int):
    response: Response = await beheerder.patch("/modules/5/object/maatregel/1", json={"roles": roles})

    assert response.status_code == expected_status, response.text
    if expected_status >= 300:
        return

    new_draft: ModuleObjectsTable = await _fetch_draft(ctx.session, uuid.UUID(response.json()["id"]))
    assert new_draft.roles == roles


@pytest.mark.parametrize(
    "payload, invalid_field",
    [
        pytest.param({"title": "<b>Bold</b> title"}, "title", id="html-in-plain-text-field"),
        pytest.param({"description": "<script>alert(1)</script>"}, "description", id="forbidden-html-tag"),
        pytest.param({"hierarchy_code": "maatregel-1"}, "hierarchy_code", id="code-of-a-disallowed-type"),
        pytest.param({"hierarchy_code": "beleidsdoel-999999"}, "hierarchy_code", id="code-that-does-not-exist"),
        pytest.param({"gebiedengroep_code": "beleidsdoel-1"}, "gebiedengroep_code", id="wrong-type-for-gebiedengroep"),
        pytest.param(
            {
                "description": '<p><a data-hint-type="gebiedsaanwijzing" data-code="gebiedsaanwijzing-999999" '
                'href="#">Gebied</a></p>'
            },
            "description",
            id="gebiedsaanwijzing-in-text-that-does-not-exist",
        ),
    ],
)
async def test_invalid_body_returns_422(beheerder: httpx2.AsyncClient, payload: dict[str, Any], invalid_field: str):
    response: Response = await beheerder.patch("/modules/5/object/beleidskeuze/1", json=payload)

    assert response.status_code == 422, response.text
    assert invalid_field in {error["loc"][-1] for error in response.json()["detail"]}


@pytest.mark.parametrize(
    "target_codes",
    [
        pytest.param(["gebied-2"], id="vigerend-gebied"),
        pytest.param(["gebiedengroep-1"], id="vigerend-gebiedengroep"),
        pytest.param(["gebied-510", "gebiedengroep-510"], id="created-in-this-module"),
        pytest.param(["gebied-2", "gebied-510"], id="vigerend-and-created-in-this-module"),
        pytest.param(["gebied-3"], id="terminate-that-was-removed-from-the-module"),
    ],
)
async def test_target_codes_accepts_vigerend_and_own_module_codes(
    beheerder: httpx2.AsyncClient, ctx: Context, target_codes: list[str]
):
    response: Response = await beheerder.patch(
        "/modules/5/object/gebiedsaanwijzing/510", json={"target_codes": target_codes}
    )

    assert response.status_code == 200, response.text
    new_draft: ModuleObjectsTable = await _fetch_draft(ctx.session, uuid.UUID(response.json()["id"]))
    assert new_draft.target_codes == target_codes


@pytest.mark.parametrize(
    "target_codes, invalid_codes",
    [
        pytest.param(["gebied-610"], ["gebied-610"], id="created-in-another-module"),
        pytest.param(["gebied-511"], ["gebied-511"], id="hidden-in-this-module"),
        pytest.param(["gebied-1"], ["gebied-1"], id="terminated-in-this-module"),
        pytest.param(["gebied-4"], ["gebied-4"], id="end-validity-in-the-past"),
        pytest.param(["gebied-5"], ["gebied-5"], id="start-validity-in-the-future"),
        pytest.param(["gebied-999999"], ["gebied-999999"], id="does-not-exist"),
        pytest.param(["gebied-2", "gebied-610"], ["gebied-610"], id="only-the-invalid-code-is-reported"),
    ],
)
async def test_target_codes_rejects_codes_not_usable_in_the_module(
    beheerder: httpx2.AsyncClient, target_codes: list[str], invalid_codes: list[str]
):
    response: Response = await beheerder.patch(
        "/modules/5/object/gebiedsaanwijzing/510", json={"target_codes": target_codes}
    )

    assert response.status_code == 422, response.text
    errors: list[dict[str, Any]] = [error for error in response.json()["detail"] if error["loc"][-1] == "target_codes"]
    assert len(errors) == 1
    message: str = errors[0]["msg"]
    for invalid_code in invalid_codes:
        assert invalid_code in message
    for valid_code in set(target_codes) - set(invalid_codes):
        assert valid_code not in message


@pytest.mark.parametrize(
    "module_id, lineage_id, target_codes, expected_status",
    [
        pytest.param(5, 510, ["gebied-510"], 200, id="module-5-with-its-own-code"),
        pytest.param(5, 510, ["gebied-610"], 422, id="module-5-with-the-code-of-module-6"),
        pytest.param(6, 610, ["gebied-610"], 200, id="module-6-with-its-own-code"),
        pytest.param(6, 610, ["gebied-510"], 422, id="module-6-with-the-code-of-module-5"),
        pytest.param(5, 510, ["gebied-1"], 422, id="module-5-terminates-a-vigerend-code"),
        pytest.param(6, 610, ["gebied-1"], 200, id="module-6-does-not-terminate-it"),
    ],
)
async def test_target_codes_are_scoped_to_the_patched_module(
    beheerder: httpx2.AsyncClient,
    module_id: int,
    lineage_id: int,
    target_codes: list[str],
    expected_status: int,
):
    response: Response = await beheerder.patch(
        f"/modules/{module_id}/object/gebiedsaanwijzing/{lineage_id}", json={"target_codes": target_codes}
    )

    assert response.status_code == expected_status, response.text


@pytest.mark.parametrize(
    "target_codes, expected_message",
    [
        pytest.param([], "Missing required value", id="empty-list"),
        pytest.param(None, "Missing required value", id="null"),
        pytest.param(["beleidskeuze-1"], "Invalid object type", id="object-type-that-is-not-allowed"),
    ],
)
async def test_target_codes_rejects_invalid_values(
    beheerder: httpx2.AsyncClient, target_codes: list[str] | None, expected_message: str
):
    response: Response = await beheerder.patch(
        "/modules/5/object/gebiedsaanwijzing/510", json={"target_codes": target_codes}
    )

    assert response.status_code == 422, response.text
    errors: list[dict[str, Any]] = [error for error in response.json()["detail"] if error["loc"][-1] == "target_codes"]
    assert len(errors) == 1
    assert expected_message in errors[0]["msg"]


async def test_lineage_outside_the_module_returns_404(beheerder: httpx2.AsyncClient):
    response: Response = await beheerder.patch("/modules/5/object/beleidskeuze/3", json={"title": "Not in this module"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Module object niet gevonden"


async def test_empty_body_returns_400(beheerder: httpx2.AsyncClient):
    response: Response = await beheerder.patch("/modules/5/object/beleidskeuze/1", json={})

    assert response.status_code == 400
    assert response.json()["detail"] == "Niets om aan te passen"


async def test_unknown_lineage_returns_404(beheerder: httpx2.AsyncClient):
    response: Response = await beheerder.patch(
        "/modules/5/object/beleidskeuze/999999", json={"title": "Does not exist"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Object static niet gevonden"


async def test_locked_module_returns_400(beheerder: httpx2.AsyncClient, ctx: Context):
    module: ModuleTable | None = await ctx.session.get(ModuleTable, 5)
    assert module
    module.temporary_locked = True
    await ctx.session.flush()

    response: Response = await beheerder.patch("/modules/5/object/beleidskeuze/1", json={"title": "Locked out"})

    assert response.status_code == 400
    assert response.json()["detail"] == "The module is locked"


@pytest.mark.parametrize(
    "module_id, detail",
    [
        pytest.param(3, "De module is gesloten", id="closed"),
        pytest.param(999999, "Module niet gevonden", id="unknown"),
    ],
)
async def test_inaccessible_module_returns_404(beheerder: httpx2.AsyncClient, module_id: int, detail: str):
    response: Response = await beheerder.patch(
        f"/modules/{module_id}/object/beleidskeuze/1", json={"title": "Not allowed"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == detail


@pytest.mark.parametrize(
    "client_fixture, expected_status, expected_detail",
    [
        pytest.param("client", 401, "Not authenticated", id="unauthenticated"),
        pytest.param("viewer", 403, "Invalid user role", id="role-without-permission"),
        pytest.param("manager_of_module_4", 403, "Invalid user role", id="role-without-permission-and-not-owner"),
        pytest.param("beheerder", 200, None, id="role-with-permission"),
    ],
)
async def test_permission_matrix(
    request: FixtureRequest,
    client_fixture: str,
    expected_status: int,
    expected_detail: str | None,
):
    test_client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    response: Response = await test_client.patch(
        "/modules/5/object/beleidskeuze/1", json={"title": "Patched by a role"}
    )

    assert response.status_code == expected_status, response.text
    if expected_detail is not None:
        assert response.json()["detail"] == expected_detail


@pytest.mark.parametrize(
    "lineage_id, expected_status",
    [
        pytest.param(510, 200, id="owner-of-the-object"),
        pytest.param(1, 403, id="not-owner-of-the-object"),
    ],
)
async def test_owner_may_patch_without_the_role_permission(
    owner_1: httpx2.AsyncClient, lineage_id: int, expected_status: int
):
    response: Response = await owner_1.patch(
        f"/modules/5/object/beleidskeuze/{lineage_id}", json={"title": "Patched by the owner"}
    )

    assert response.status_code == expected_status, response.text
