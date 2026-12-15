import httpx2
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tables.publications import PublicationEnvironmentTable
from tests.conftest import Context
from tests.fixtures.internal.spec.publications import PublicationEnvironmentSpec
from tests.fixtures.internal.types import Ref


async def test_edit_environment_code_is_persisted_in_db(
    beheerder: httpx2.AsyncClient, session: AsyncSession, ctx: Context
):
    environment_id = ctx.f.primary_key_uuid(Ref(PublicationEnvironmentSpec, "publication_environment_pre"))
    response = await beheerder.post(f"/publication-environments/{environment_id}", json={"code": "ACC"})

    assert response.status_code == 200, response.text
    row: PublicationEnvironmentTable | None = await session.get(
        PublicationEnvironmentTable, environment_id, populate_existing=True
    )
    assert row is not None
    assert row.code == "ACC"


async def test_edit_environment_code_too_long_is_rejected(beheerder: httpx2.AsyncClient, ctx: Context):
    environment_id = ctx.f.primary_key_uuid(Ref(PublicationEnvironmentSpec, "publication_environment_pre"))
    response = await beheerder.post(f"/publication-environments/{environment_id}", json={"code": "X" * 33})

    assert response.status_code == 422, response.text


async def test_detail_environment_returns_code(beheerder: httpx2.AsyncClient, ctx: Context):
    expected: PublicationEnvironmentSpec = ctx.f.find(
        Ref(PublicationEnvironmentSpec, "publication_environment_pre")
    ).spec
    response = await beheerder.get(f"/publication-environments/{expected.id}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == str(expected.id)
    assert body["code"] == expected.code
