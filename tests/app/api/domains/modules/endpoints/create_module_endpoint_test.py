import uuid

import httpx2
import pytest
from pytest import FixtureRequest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.domains.modules.types import ModuleStatusCodeInternal
from app.core.tables.modules import ModuleStatusHistoryTable, ModuleTable
from tests.conftest import Context
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


async def _statuses(session: AsyncSession, module_id: int) -> list[ModuleStatusHistoryTable]:
    return list(
        await session.scalars(select(ModuleStatusHistoryTable).where(ModuleStatusHistoryTable.module_id == module_id))
    )


def _payload(
    manager_1: uuid.UUID,
    manager_2: uuid.UUID | None = None,
    title: str = "A brand new module",
    description: str = "Description of the new module",
) -> dict:
    body: dict = {
        "title": title,
        "description": description,
        "module_manager_1_id": str(manager_1),
    }
    if manager_2 is not None:
        body["module_manager_2_id"] = str(manager_2)
    return body


async def test_creates_a_module(beheerder: httpx2.AsyncClient, ctx: Context):
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))
    manager_1: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))
    manager_2: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "ambtenaar"))

    response = await beheerder.post("/modules", json=_payload(manager_1, manager_2))

    assert response.status_code == 200, response.text
    module_id: int = response.json()["module_id"]

    module = await ctx.session.get(ModuleTable, module_id)
    assert module
    assert module.title == "A brand new module"
    assert module.description == "Description of the new module"
    assert module.module_manager_1_id == manager_1
    assert module.module_manager_2_id == manager_2
    assert module.activated is False
    assert module.closed is False
    assert module.successful is False
    assert module.temporary_locked is False
    assert module.created_by_id == beheerder_uuid
    assert module.modified_by_id == beheerder_uuid


async def test_creates_an_initial_niet_actief_status(beheerder: httpx2.AsyncClient, ctx: Context):
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))
    manager_1: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))

    response = await beheerder.post("/modules", json=_payload(manager_1))

    assert response.status_code == 200, response.text
    module_id: int = response.json()["module_id"]

    statuses = await _statuses(ctx.session, module_id)
    assert len(statuses) == 1
    assert statuses[0].status == ModuleStatusCodeInternal.Niet_Actief
    assert statuses[0].created_by_id == beheerder_uuid


async def test_creates_a_module_without_second_manager(beheerder: httpx2.AsyncClient, ctx: Context):
    manager_1: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))

    response = await beheerder.post("/modules", json=_payload(manager_1))

    assert response.status_code == 200, response.text
    module = await ctx.session.get(ModuleTable, response.json()["module_id"])
    assert module
    assert module.module_manager_2_id is None


async def test_duplicate_managers_returns_400(beheerder: httpx2.AsyncClient, ctx: Context):
    manager_1: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))

    response = await beheerder.post("/modules", json=_payload(manager_1, manager_1))

    assert response.status_code == 400
    assert response.json()["detail"] == "Duplicate manager"


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"title": "ab"}, id="title-too-short"),
        pytest.param({"description": "ab"}, id="description-too-short"),
        pytest.param({"module_manager_1_id": None}, id="missing-manager-1"),
        pytest.param({"module_manager_1_id": "not-a-uuid"}, id="manager-1-not-a-uuid"),
    ],
)
async def test_invalid_body_returns_422(beheerder: httpx2.AsyncClient, ctx: Context, overrides: dict):
    manager_1: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))
    body: dict = _payload(manager_1)
    for key, value in overrides.items():
        if value is None:
            body.pop(key, None)
        else:
            body[key] = value

    response = await beheerder.post("/modules", json=body)

    assert response.status_code == 422, response.text


@pytest.mark.parametrize(
    "client_fixture, expected_status, expected_detail",
    [
        pytest.param("client", 401, "Not authenticated", id="unauthenticated"),
        pytest.param("ambtenaar", 403, "Invalid user role", id="role-without-permission"),
        pytest.param("beheerder", 200, None, id="user-with-permission"),
    ],
)
async def test_permission_matrix(
    request: FixtureRequest,
    ctx: Context,
    client_fixture: str,
    expected_status: int,
    expected_detail: str,
):
    test_client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    manager_1: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))

    response = await test_client.post("/modules", json=_payload(manager_1))

    assert response.status_code == expected_status, response.text
    if expected_detail is not None:
        assert response.json()["detail"] == expected_detail
