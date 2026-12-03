import httpx2

from tests.conftest import Context
from tests.fixtures.internal.spec.input_geo_onderverdeling_spec import InputGeoOnderverdelingSpec
from tests.fixtures.internal.spec.input_geo_werkingsgebied_spec import InputGeoWerkingsgebiedenSpec
from tests.fixtures.internal.types import Ref


async def test_detail_includes_onderverdelingen(client: httpx2.AsyncClient, ctx: Context):
    werkingsgebied_id = ctx.f.primary_key_uuid(Ref(InputGeoWerkingsgebiedenSpec, "water_v3"))

    response = await client.get(f"/input-geo/werkingsgebieden/detail/{werkingsgebied_id}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == str(werkingsgebied_id)
    assert {o["id"] for o in body["onderverdelingen"]} == {
        str(u)
        for u in ctx.f.find_uuids(
            [Ref(InputGeoOnderverdelingSpec, "sea_v3"), Ref(InputGeoOnderverdelingSpec, "river_v3")]
        )
    }


async def test_detail_unknown_id_returns_404(client: httpx2.AsyncClient):
    response = await client.get("/input-geo/werkingsgebieden/detail/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404
