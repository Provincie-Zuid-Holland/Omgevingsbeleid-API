import uuid

import httpx2
from sqlalchemy import select

from app.core.tables.modules import ModuleObjectsTable
from app.core.tables.others import AreasTable
from tests.conftest import Context
from tests.fixtures.internal.spec.input_geo_onderverdeling_spec import InputGeoOnderverdelingSpec
from tests.fixtures.internal.spec.input_geo_werkingsgebied_spec import InputGeoWerkingsgebiedenSpec
from tests.fixtures.internal.spec.modules import ModuleGebiedengroepSpec
from tests.fixtures.internal.types import Ref


async def test_use_creates_gebieden_with_areas_for_each_onderverdeling(beheerder: httpx2.AsyncClient, ctx: Context):
    gebiedengroep = ctx.f.find(Ref(ModuleGebiedengroepSpec, "mod_5_gebiedengroep_510")).spec
    werkingsgebied_id = ctx.f.primary_key_uuid(Ref(InputGeoWerkingsgebiedenSpec, "water_v3"))

    response = await beheerder.patch(
        f"/modules/{gebiedengroep.module_id}/object/gebiedengroep/{gebiedengroep.object_id}/use/{werkingsgebied_id}"
    )

    assert response.status_code == 200, response.text
    new_groep = await ctx.s.get(ModuleObjectsTable, uuid.UUID(response.json()["UUID"]))
    assert new_groep.source_uuid == werkingsgebied_id
    assert new_groep.source_title == "Water"

    gebieden = (
        await ctx.s.scalars(
            select(ModuleObjectsTable).where(
                ModuleObjectsTable.module_id == gebiedengroep.module_id,
                ModuleObjectsTable.code.in_(new_groep.gebieden),
            )
        )
    ).all()
    areas = (await ctx.s.scalars(select(AreasTable).where(AreasTable.id.in_([g.area_id for g in gebieden])))).all()
    # An unchanged geometry reuses the existing area, so compare on the geometry's hash instead of the source id
    onderverdelingen = [ctx.f.find(Ref(InputGeoOnderverdelingSpec, key)).spec for key in ["sea_v3", "river_v3"]]
    assert {a.source_geometry_hash for a in areas} == {o.geometry_hash[:64] for o in onderverdelingen}


async def test_use_twice_does_not_create_a_new_version(beheerder: httpx2.AsyncClient, ctx: Context):
    gebiedengroep = ctx.f.find(Ref(ModuleGebiedengroepSpec, "mod_5_gebiedengroep_510")).spec
    werkingsgebied_id = ctx.f.primary_key_uuid(Ref(InputGeoWerkingsgebiedenSpec, "water_v3"))
    url = f"/modules/{gebiedengroep.module_id}/object/gebiedengroep/{gebiedengroep.object_id}/use/{werkingsgebied_id}"

    first = await beheerder.patch(url)
    second = await beheerder.patch(url)

    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert second.json()["UUID"] == first.json()["UUID"]
