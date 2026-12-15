import uuid

import httpx2
import pytest
from pytest import FixtureRequest

from app.core.tables.modules import ModuleTable
from tests.conftest import Context
from tests.fixtures.internal.spec.modules.module_spec import ModuleSpec
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


async def test_edits_module_fields(beheerder: httpx2.AsyncClient, ctx: Context):
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))

    response = await beheerder.post(
        "/modules/1",
        json={"title": "An edited title", "description": "An edited description"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["message"] == "OK"

    module = await ctx.session.get(ModuleTable, 1)
    assert module
    assert module.title == "An edited title"
    assert module.description == "An edited description"
    assert module.modified_by_id == beheerder_uuid


async def test_partial_update_leaves_other_fields_untouched(beheerder: httpx2.AsyncClient, ctx: Context):
    original_description: str = ctx.f.find(Ref(ModuleSpec, "module_1")).spec.description

    response = await beheerder.post("/modules/1", json={"title": "Only the title changes"})

    assert response.status_code == 200, response.text
    module = await ctx.session.get(ModuleTable, 1)
    assert module
    assert module.title == "Only the title changes"
    assert module.description == original_description


async def test_can_lock_module(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await beheerder.post("/modules/1", json={"temporary_locked": True})

    assert response.status_code == 200, response.text
    module = await ctx.session.get(ModuleTable, 1)
    assert module
    assert module.temporary_locked is True


async def test_can_change_module_manager(beheerder: httpx2.AsyncClient, ctx: Context):
    new_manager: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))

    response = await beheerder.post("/modules/1", json={"module_manager_1_id": str(new_manager)})

    assert response.status_code == 200, response.text
    module = await ctx.session.get(ModuleTable, 1)
    assert module
    assert module.module_manager_1_id == new_manager


async def test_empty_body_returns_400(beheerder: httpx2.AsyncClient):
    response = await beheerder.post("/modules/1", json={})

    assert response.status_code == 400
    assert response.json()["detail"] == "Nothing to update"


async def test_duplicate_managers_returns_400(beheerder: httpx2.AsyncClient, ctx: Context):
    manager: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))

    response = await beheerder.post(
        "/modules/1",
        json={"module_manager_1_id": str(manager), "module_manager_2_id": str(manager)},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Duplicate manager"


@pytest.mark.parametrize(
    "body",
    [
        pytest.param({"title": "ab"}, id="title-too-short"),
        pytest.param({"description": "ab"}, id="description-too-short"),
        pytest.param({"module_manager_1_id": "not-a-uuid"}, id="manager-1-not-a-uuid"),
    ],
)
async def test_invalid_body_returns_422(beheerder: httpx2.AsyncClient, body: dict):
    response = await beheerder.post("/modules/1", json=body)

    assert response.status_code == 422, response.text


async def test_closed_module_returns_404(beheerder: httpx2.AsyncClient):
    response = await beheerder.post("/modules/3", json={"title": "Cannot edit a closed module"})

    assert response.status_code == 404
    assert response.json()["detail"] == "De module is gesloten"


async def test_unknown_module_returns_404(beheerder: httpx2.AsyncClient):
    response = await beheerder.post("/modules/999999", json={"title": "No such module"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Module niet gevonden"


async def test_module_manager_without_role_permission_can_edit(manager_of_module_4: httpx2.AsyncClient, ctx: Context):
    # The ambtenaar role lacks module_can_edit_module, but is manager of module 4,
    # so the manager whitelist grants access.
    response = await manager_of_module_4.post("/modules/4", json={"title": "Edited by the manager"})

    assert response.status_code == 200, response.text
    module = await ctx.session.get(ModuleTable, 4)
    assert module
    assert module.title == "Edited by the manager"


@pytest.mark.parametrize(
    "client_fixture, expected_status, expected_detail",
    [
        pytest.param("client", 401, "Not authenticated", id="unauthenticated"),
        pytest.param("ambtenaar", 403, "Invalid user role", id="role-without-permission"),
        pytest.param("beheerder", 200, None, id="user-with-permission"),
    ],
)
async def test_permission_matrix(
    request: FixtureRequest, client_fixture: str, expected_status: int, expected_detail: str
):
    test_client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)

    # Module 2 is not managed by the ambtenaar, so the whitelist does not apply here.
    response = await test_client.post("/modules/2", json={"title": "A new title for module 2"})

    assert response.status_code == expected_status, response.text
    if expected_detail is not None:
        assert response.json()["detail"] == expected_detail
