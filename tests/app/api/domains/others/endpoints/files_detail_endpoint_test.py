import uuid

import httpx2
import pytest

from app.api.domains.others.types import StorageFileBasic
from tests.conftest import Context
from tests.fixtures.internal.spec.storage_file_spec import StorageFileSpec
from tests.fixtures.internal.types import Ref


@pytest.mark.parametrize("client_fixture", ["beheerder", "ambtenaar"])
@pytest.mark.parametrize("file_key", ["file_1", "file_2", "file_3"])
async def test_returns_the_requested_storage_file(
    request: pytest.FixtureRequest, ctx: Context, client_fixture: str, file_key: str
):
    client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    expected: StorageFileSpec = ctx.f.find(Ref(StorageFileSpec, file_key)).spec

    response = await client.get(f"/storage-files/{expected.id}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == str(expected.id)
    assert body["checksum"] == expected.checksum
    assert body["filename"] == expected.filename
    assert body["content_type"] == expected.content_type
    assert body["size"] == expected.size
    assert body["created_by_id"] == str(expected.created_by_id)


async def test_response_matches_the_storage_file_model_geometry(beheerder: httpx2.AsyncClient, ctx: Context):
    document_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(StorageFileSpec, "file_1"))

    body: dict = (await beheerder.get(f"/storage-files/{document_uuid}")).json()

    assert set(body.keys()) == set(StorageFileBasic.model_fields)


async def test_unknown_uuid_returns_404(beheerder: httpx2.AsyncClient):
    response = await beheerder.get("/storage-files/00000000-0000-0000-0000-00000000dead")

    assert response.status_code == 404
    assert response.json()["detail"] == "Storage file niet gevonden"


async def test_unauthenticated_returns_401(client: httpx2.AsyncClient, ctx: Context):
    document_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(StorageFileSpec, "file_1"))

    response = await client.get(f"/storage-files/{document_uuid}")

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"
