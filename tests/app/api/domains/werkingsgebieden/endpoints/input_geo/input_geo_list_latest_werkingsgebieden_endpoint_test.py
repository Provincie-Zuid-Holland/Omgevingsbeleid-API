import httpx2

from tests.conftest import Context
from tests.fixtures.internal.spec.input_geo_werkingsgebied_spec import InputGeoWerkingsgebiedenSpec
from tests.fixtures.internal.types import Ref


async def test_latest_returns_only_newest_version_per_title(client: httpx2.AsyncClient, ctx: Context):
    response = await client.get("/input-geo/werkingsgebieden/latest", params={"limit": 100})

    assert response.status_code == 200, response.text
    ids = {r["id"] for r in response.json()["results"]}
    assert str(ctx.f.primary_key_uuid(Ref(InputGeoWerkingsgebiedenSpec, "nature_v3"))) in ids
    assert str(ctx.f.primary_key_uuid(Ref(InputGeoWerkingsgebiedenSpec, "nature_v1"))) not in ids
