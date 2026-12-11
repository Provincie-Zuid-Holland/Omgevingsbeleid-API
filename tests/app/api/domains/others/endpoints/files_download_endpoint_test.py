import httpx2
import pytest

from tests.conftest import Context
from tests.fixtures.internal.spec.storage_file_spec import StorageFileSpec
from tests.fixtures.internal.types import Ref


@pytest.mark.parametrize("client_fixture", ["beheerder", "ambtenaar"])
@pytest.mark.parametrize("file_key", ["file_1", "file_2", "file_3"])
async def test_downloads_the_requested_storage_file(
    request: pytest.FixtureRequest, ctx: Context, client_fixture: str, file_key: str
):
    client: httpx2.AsyncClient = request.getfixturevalue(client_fixture)
    expected: StorageFileSpec = ctx.f.find(Ref(StorageFileSpec, file_key)).spec

    response = await client.get(f"/storage-files/{expected.id}/download")

    assert response.status_code == 200, response.text
    assert response.content == expected.binary
    assert response.headers["Content-Type"] == expected.content_type
    assert response.headers["Content-Disposition"] == f"attachment; filename={expected.filename}"
    assert response.headers["Content-Length"] == str(expected.size)
    assert response.headers["Access-Control-Expose-Headers"] == "Content-Disposition"


async def test_unknown_uuid_returns_404(beheerder: httpx2.AsyncClient):
    response = await beheerder.get("/storage-files/00000000-0000-0000-0000-00000000dead/download")

    assert response.status_code == 404
    assert response.json()["detail"] == "Storage file niet gevonden"


async def test_unauthenticated_can_download(client: httpx2.AsyncClient, ctx: Context):
    document: StorageFileSpec = ctx.f.find(Ref(StorageFileSpec, "file_1")).spec
    response = await client.get(f"/storage-files/{document.id}/download")

    assert response.status_code == 200, response.text
    assert response.content == document.binary
