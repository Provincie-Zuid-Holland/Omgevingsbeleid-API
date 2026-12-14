import uuid

import httpx2
import pytest
from pytest import FixtureRequest
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.tables.others import ChangeLogTable
from app.core.tables.users import UsersTable
from tests.conftest import Context
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref

# allowed_roles for the edit_user resolver
ALLOWED_ROL = "Regisseur Omgevingsbeleid"

# A uuid that is guaranteed not to match any seeded user.
NONEXISTENT_UUID = uuid.UUID("00000000-0000-0000-0000-00000000dead")


@pytest.fixture()
def target_uuid(ctx: Context) -> uuid.UUID:
    return ctx.f.primary_key_uuid(Ref(UserSpec, "viewer"))


async def test_edit_user_success(beheerder: httpx2.AsyncClient, target_uuid: uuid.UUID, session: AsyncSession):
    payload = {
        "name": "Edited Name",
        "email": "edited@pzh.nl",
        "roles": [ALLOWED_ROL],
    }

    response = await beheerder.post(f"/users/{target_uuid}", json=payload)
    assert response.status_code == 200, response.text
    assert response.json()["message"] == "OK"

    row: UsersTable | None = await session.get(UsersTable, target_uuid, options=[selectinload(UsersTable.user_roles)])
    assert row is not None
    assert row.name == "Edited Name"
    assert row.email == "edited@pzh.nl"
    assert row.roles == [ALLOWED_ROL]
    assert row.is_active is True


async def test_edit_user_deactivate_and_reactivate(
    beheerder: httpx2.AsyncClient, target_uuid: uuid.UUID, session: AsyncSession
):
    deactivate = await beheerder.post(f"/users/{target_uuid}", json={"is_active": False})
    assert deactivate.status_code == 200, deactivate.text
    row: UsersTable | None = await session.get(UsersTable, target_uuid, options=[selectinload(UsersTable.user_roles)])
    assert row is not None
    assert row.is_active is False

    reactivate = await beheerder.post(f"/users/{target_uuid}", json={"is_active": True})
    assert reactivate.status_code == 200, reactivate.text
    await session.refresh(row)
    assert row.is_active is True


async def test_edit_user_writes_changelog_without_password(
    beheerder: httpx2.AsyncClient, target_uuid: uuid.UUID, ctx: Context
):
    response = await beheerder.post(f"/users/{target_uuid}", json={"name": "Edited Name"})
    assert response.status_code == 200, response.text

    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))
    change_log: ChangeLogTable | None = await ctx.session.scalar(
        select(ChangeLogTable)
        .where(ChangeLogTable.action_type == "edit_user")
        .order_by(desc(ChangeLogTable.created_date))
    )
    assert change_log is not None
    assert change_log.created_by_id == beheerder_uuid

    assert '"name": "Viewer"' in (change_log.before or "")
    assert '"name": "Edited Name"' in (change_log.after or "")
    assert "password" not in (change_log.before or "")
    assert "password" not in (change_log.after or "")
    assert "password_hashed" not in (change_log.before or "")
    assert "password_hashed" not in (change_log.after or "")


async def test_edit_user_email_already_in_use(
    beheerder: httpx2.AsyncClient, target_uuid: uuid.UUID, session: AsyncSession, ctx: Context
):
    # Try to steal the beheerder's email.
    response = await beheerder.post(f"/users/{target_uuid}", json={"email": "beheerder@pzh.nl"})
    assert response.status_code == 400
    assert response.json()["detail"] == "Email already in use"

    # The target kept its own email.
    row: UsersTable | None = await session.get(UsersTable, target_uuid, options=[selectinload(UsersTable.user_roles)])
    assert row is not None
    assert row.email == "viewer@pzh.nl"


async def test_edit_user_same_email_is_allowed(beheerder: httpx2.AsyncClient, target_uuid: uuid.UUID):
    # Re-submitting the user's own email must not trip the "already in use" guard.
    response = await beheerder.post(
        f"/users/{target_uuid}",
        json={"email": "viewer@pzh.nl", "name": "Renamed"},
    )
    assert response.status_code == 200, response.text


@pytest.mark.parametrize(
    "client_fixture, use_existing_user, payload, expected_status, expected_detail",
    [
        # Cant be done without an account.
        pytest.param("client", True, {"name": "X"}, 401, "Not authenticated", id="unauthenticated"),
        # Ambtenaar lacks `user_can_edit_user`.
        pytest.param("ambtenaar", True, {"name": "X"}, 403, "Invalid user role", id="no_permission"),
        # An empty body has nothing to change.
        pytest.param("beheerder", True, {}, 400, "Nothing to update", id="nothing_to_update"),
        # Editing a user that does not exist.
        pytest.param("beheerder", False, {"name": "X"}, 400, "User does not exist", id="user_does_not_exist"),
        # The resulting email must be valid (EditUser has no field validator, so this is a 400, not 422).
        pytest.param("beheerder", True, {"email": "not-an-email"}, 400, "Invalid email", id="invalid_email"),
        # "Technisch Beheerder" is not in the regisseur's allowed_roles.
        pytest.param("regisseur", True, {"roles": ["Technisch Beheerder"]}, 400, "Invalid Roles", id="disallowed_role"),
        # Roles must not be empty.
        pytest.param("beheerder", True, {"roles": []}, 400, "At least one role is required", id="no_roles"),
    ],
)
async def test_edit_user_rejected(
    request: FixtureRequest,
    target_uuid: uuid.UUID,
    client_fixture: str,
    use_existing_user: bool,
    payload: dict,
    expected_status: int,
    expected_detail: str,
):
    test_client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    target: uuid.UUID = target_uuid if use_existing_user else NONEXISTENT_UUID

    response = await test_client.post(f"/users/{target}", json=payload)
    assert response.status_code == expected_status, response.text
    assert response.json()["detail"] == expected_detail


@pytest.mark.parametrize(
    "client_fixture, target_key, payload, expected_status",
    [
        pytest.param("regisseur", "publiceerder", {"is_active": False}, 200, id="regisseur_deactivates_publiceerder"),
        pytest.param("regisseur", "viewer", {"roles": ["Publiceerder"]}, 200, id="regisseur_assigns_publiceerder"),
        pytest.param("regisseur", "beheerder", {"is_active": False}, 400, id="regisseur_deactivates_beheerder"),
        pytest.param("regisseur", "beheerder", {"roles": ["Basic"]}, 400, id="regisseur_removes_beheerder_role"),
        pytest.param("regisseur", "viewer", {"roles": ["Technisch Beheerder"]}, 400, id="regisseur_assigns_beheerder"),
        pytest.param("beheerder", "publiceerder", {"is_active": False}, 200, id="beheerder_deactivates_publiceerder"),
        pytest.param("beheerder", "viewer", {"roles": ["Technisch Beheerder"]}, 200, id="beheerder_assigns_beheerder"),
        pytest.param("beheerder", "regisseur", {"is_active": False}, 200, id="beheerder_deactivates_regisseur"),
    ],
)
async def test_edit_user_per_logged_in_role(
    request: FixtureRequest,
    ctx: Context,
    client_fixture: str,
    target_key: str,
    payload: dict,
    expected_status: int,
):
    test_client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    target: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, target_key))

    response = await test_client.post(f"/users/{target}", json=payload)
    assert response.status_code == expected_status, response.text
