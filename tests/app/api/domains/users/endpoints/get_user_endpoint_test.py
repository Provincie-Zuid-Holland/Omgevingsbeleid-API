import httpx2
import pytest

from app.api.domains.users.types import User
from tests.conftest import Context
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


@pytest.mark.parametrize("user_key", ["beheerder", "ambtenaar", "viewer"])
async def test_returns_the_requested_user(beheerder: httpx2.AsyncClient, ctx: Context, user_key: str):
    expected: UserSpec = ctx.f.find(Ref(UserSpec, user_key)).spec

    body = (await beheerder.get(f"/users/{expected.id}")).json()

    assert body["id"] == str(expected.id)
    assert body["email"] == expected.email
    assert body["roles"] == expected.roles
    assert body["name"] == expected.name


async def test_any_authenticated_user_can_fetch_a_user(ambtenaar: httpx2.AsyncClient, ctx: Context):
    target: UserSpec = ctx.f.find(Ref(UserSpec, "beheerder")).spec

    response = await ambtenaar.get(f"/users/{target.id}")

    assert response.status_code == 200, response.text
    assert response.json()["id"] == str(target.id)


async def test_response_matches_the_user_model_geometry(beheerder: httpx2.AsyncClient, ctx: Context):
    target: UserSpec = ctx.f.find(Ref(UserSpec, "beheerder")).spec

    body: dict = (await beheerder.get(f"/users/{target.id}")).json()

    assert set(body.keys()) == set(User.model_fields)


async def test_unknown_uuid_returns_400(beheerder: httpx2.AsyncClient):
    response = await beheerder.get("/users/00000000-0000-0000-0000-0000000000aa")

    assert response.status_code == 400
    assert response.json()["detail"] == "User does not exist"


async def test_unauthenticated_returns_401(client: httpx2.AsyncClient, ctx: Context):
    target: UserSpec = ctx.f.find(Ref(UserSpec, "beheerder")).spec

    response = await client.get(f"/users/{target.id}")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"
