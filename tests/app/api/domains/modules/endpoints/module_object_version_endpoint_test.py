import uuid
from uuid import UUID

import httpx2
import pytest
from pytest import FixtureRequest

from tests.conftest import Context
from tests.fixtures.internal.spec.modules import ModuleGebiedSpec, ModuleMaatregelSpec
from tests.fixtures.internal.spec.modules.module_beleidsdoel_spec import ModuleBeleidsdoelSpec
from tests.fixtures.internal.spec.modules.module_beleidskeuze_spec import ModuleBeleidskeuzeSpec
from tests.fixtures.internal.spec.objects import GebiedSpec, MaatregelSpec
from tests.fixtures.internal.types import Ref


@pytest.mark.parametrize(
    "key",
    [
        pytest.param("mod_1_beleidsdoel_1_first_entry", id="first-version"),
        pytest.param("mod_1_beleidsdoel_1_second_entry", id="middle-version"),
        pytest.param("mod_1_beleidsdoel_1_third_entry", id="latest-version"),
    ],
)
async def test_returns_the_requested_version(beheerder: httpx2.AsyncClient, ctx: Context, key: str):
    record = ctx.f.find(Ref(ModuleBeleidsdoelSpec, key))
    expected_object: ModuleBeleidsdoelSpec = record.spec

    response = await beheerder.get(f"/modules/1/object/beleidsdoel/version/{expected_object.id}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == str(expected_object.id)
    assert body["code"] == "beleidsdoel-1"
    assert body["title"] == expected_object.title


async def test_unknown_module_returns_404(beheerder: httpx2.AsyncClient, ctx: Context):
    object_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(ModuleBeleidsdoelSpec, "mod_1_beleidsdoel_1_first_entry"))

    response = await beheerder.get(f"/modules/999999/object/beleidsdoel/version/{object_uuid}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Module niet gevonden"


@pytest.mark.parametrize(
    "path, ref",
    [
        pytest.param("/modules/1/object/beleidsdoel/version", None, id="unknown-uuid"),
        pytest.param(
            "/modules/5/object/beleidsdoel/version",
            Ref(ModuleBeleidsdoelSpec, "mod_1_beleidsdoel_1_first_entry"),
            id="object-of-other-module",
        ),
        pytest.param(
            "/modules/5/object/beleidsdoel/version",
            Ref(ModuleBeleidskeuzeSpec, "mod_5_beleidskeuze_510_first_entry"),
            id="object-of-other-type",
        ),
    ],
)
async def test_unknown_module_object_returns_404(
    beheerder: httpx2.AsyncClient, ctx: Context, path: str, ref: Ref | None
):
    object_uuid: uuid.UUID = ctx.f.primary_key_uuid(ref) if ref else uuid.uuid4()

    response = await beheerder.get(f"{path}/{object_uuid}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Module Object niet gevonden"


async def test_hidden_module_object_returns_404(beheerder: httpx2.AsyncClient, ctx: Context):
    object_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(ModuleGebiedSpec, "mod_5_gebied_511"))

    response = await beheerder.get(f"/modules/5/object/gebied/version/{object_uuid}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Module Object Context is verwijderd"


async def test_requires_authentication(client: httpx2.AsyncClient, ctx: Context):
    object_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(ModuleBeleidsdoelSpec, "mod_1_beleidsdoel_1_first_entry"))

    response = await client.get(f"/modules/1/object/beleidsdoel/version/{object_uuid}")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


@pytest.mark.parametrize(
    "client_fixture, module_id, ref, expected_status, expected_detail",
    [
        pytest.param(
            "client",
            1,
            Ref(ModuleBeleidsdoelSpec, "mod_1_beleidsdoel_1_first_entry"),
            200,
            None,
            id="anonymous-module-past-minimum-status",
        ),
        pytest.param(
            "client",
            2,
            None,
            401,
            "module objects lacks the minimum status for view.",
            id="anonymous-module-below-minimum-status",
        ),
        pytest.param(
            "beheerder",
            2,
            None,
            404,
            "Module Object niet gevonden",
            id="authenticated-module-below-minimum-status",
        ),
    ],
)
async def test_revisions_minimum_status(
    request: FixtureRequest,
    ctx: Context,
    client_fixture: str,
    module_id: int,
    ref: Ref | None,
    expected_status: int,
    expected_detail: str | None,
):
    test_client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    object_uuid: uuid.UUID = ctx.f.primary_key_uuid(ref) if ref else uuid.uuid4()

    response = await test_client.get(f"/revisions/{module_id}/beleidsdoel/version/{object_uuid}")

    assert response.status_code == expected_status, response.text
    if expected_detail is not None:
        assert response.json()["detail"] == expected_detail


@pytest.mark.parametrize(
    "url_prefix, object_ref, user, expected_gebied_refs",
    [
        pytest.param(
            "/modules/1/object/maatregel/version",
            Ref(ModuleMaatregelSpec, "maatregel_6_mod_1"),
            "beheerder",
            [Ref(GebiedSpec, "nature_west_v1"), Ref(GebiedSpec, "nature_east_v1")],
            id="module-with-same-gebied",
        ),
        pytest.param(
            "/modules/5/object/maatregel/version",
            Ref(ModuleMaatregelSpec, "maatregel_6_mod_5"),
            "beheerder",
            [Ref(GebiedSpec, "nature_south_v1")],
            id="module-with-different-target",
        ),
        pytest.param(
            "/modules/6/object/maatregel/version",
            Ref(ModuleMaatregelSpec, "maatregel_6_mod_6"),
            "beheerder",
            [Ref(ModuleGebiedSpec, "nature_west_v1_mod_6"), Ref(GebiedSpec, "nature_east_v1")],
            id="module-with-newer-version-of-target",
        ),
    ],
)
async def test_module_test_gebiedsaanwijzingen_from_text(
    request: FixtureRequest, ctx: Context, url_prefix: str, object_ref: Ref, user: str, expected_gebied_refs: list[Ref]
):
    client: httpx2.AsyncClient = request.getfixturevalue(user)
    source_object: MaatregelSpec = ctx.f.find(object_ref).spec
    expected_gebied_uuids: set[str] = {str(ctx.f.primary_key_uuid(gebied_key)) for gebied_key in expected_gebied_refs}

    url: str = f"{url_prefix}/{source_object.id}"
    response = await client.get(url)
    assert response.status_code == 200

    body: dict = response.json()
    gebieden_uuids: set[UUID] = {gebied["id"] for gebied in body.get("gebiedsaanwijzingen_gebieden", [])}

    assert gebieden_uuids == expected_gebied_uuids
