from datetime import date

import pytest

from app.api.domains.werkingsgebieden.repositories.input_geo.input_geo_werkingsgebieden_repository import (
    InputGeoWerkingsgebiedenRepository,
)
from app.api.utils.pagination import Sort, SortedPagination, SortOrder
from tests.conftest import Context
from tests.fixtures.internal.spec.input_geo_onderverdeling_spec import InputGeoOnderverdelingSpec
from tests.fixtures.internal.spec.input_geo_werkingsgebied_spec import InputGeoWerkingsgebiedenSpec
from tests.fixtures.internal.types import Ref


async def test_get_by_id_loads_onderverdelingen(ctx: Context):
    row = await InputGeoWerkingsgebiedenRepository().get_by_id(
        ctx.s, ctx.f.primary_key_uuid(Ref(InputGeoWerkingsgebiedenSpec, "nature_v3"))
    )

    assert row is not None
    assert {o.id for o in row.onderverdelingen} == set(
        ctx.f.find_uuids(
            [
                Ref(InputGeoOnderverdelingSpec, "nature_west_v3"),
                Ref(InputGeoOnderverdelingSpec, "nature_east_v3"),
                Ref(InputGeoOnderverdelingSpec, "nature_noord_v3"),
            ]
        )
    )


@pytest.mark.parametrize(
    "from_date, expected_keys",
    [
        pytest.param(None, ["nature_v1", "nature_v2", "nature_v3"], id="all-versions"),
        pytest.param(date(2025, 2, 1), ["nature_v2", "nature_v3"], id="from-february"),
    ],
)
async def test_get_by_title_paginated(ctx: Context, from_date: date | None, expected_keys: list[str]):
    rows = await InputGeoWerkingsgebiedenRepository().get_by_title_paginated(ctx.s, "Nature", from_date)

    assert {r.id for r in rows} == set(ctx.f.find_uuids([Ref(InputGeoWerkingsgebiedenSpec, k) for k in expected_keys]))


async def test_get_unique_paginated_returns_only_newest_version_per_title(ctx: Context):
    pagination = SortedPagination(offset=0, limit=100, sort=Sort(column="created_date", order=SortOrder.DESC))

    result = await InputGeoWerkingsgebiedenRepository().get_unique_paginated(ctx.s, pagination)

    ids = {r.id for r in result.items}
    newest = ctx.f.find_uuids([Ref(InputGeoWerkingsgebiedenSpec, k) for k in ["nature_v3", "water_v3", "mill_v3"]])
    older = ctx.f.find_uuids(
        [Ref(InputGeoWerkingsgebiedenSpec, k) for k in ["nature_v1", "nature_v2", "water_v1", "mill_v1"]]
    )
    assert set(newest) <= ids
    assert ids.isdisjoint(older)
