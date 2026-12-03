import httpx2

from tests.conftest import Context
from tests.fixtures.internal.spec.input_geo_werkingsgebied_spec import InputGeoWerkingsgebiedenSpec
from tests.fixtures.internal.types import Ref


async def test_history_filters_on_title_and_from_date(client: httpx2.AsyncClient, ctx: Context):
    response = await client.get(
        "/input-geo/werkingsgebieden/history", params={"title": "Nature", "from_date": "2025-02-01"}
    )

    assert response.status_code == 200, response.text
    assert {r["id"] for r in response.json()} == {
        str(u)
        for u in ctx.f.find_uuids(
            [Ref(InputGeoWerkingsgebiedenSpec, "nature_v2"), Ref(InputGeoWerkingsgebiedenSpec, "nature_v3")]
        )
    }
