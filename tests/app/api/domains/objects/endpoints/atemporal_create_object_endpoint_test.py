import uuid

import httpx2
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tables.objects import ObjectsTable
from tests.conftest import Context
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


async def _get_object(session: AsyncSession, object_type: str, object_id: int) -> ObjectsTable:
    object_result = await session.scalar(select(ObjectsTable).filter(ObjectsTable.code == f"{object_type}-{object_id}"))
    assert object_result
    return object_result


async def test_creates_atemporal_object(beheerder: httpx2.AsyncClient, ctx: Context):
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))
    ambtenaar_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "ambtenaar"))
    response = await beheerder.post(
        "/verplicht-programma",
        json={
            "title": "New verplicht programma - title",
            "description": "New verplicht programma - description",
            "object_statics": {
                "owner_1_id": str(beheerder_uuid),
                "owner_2_id": str(ambtenaar_uuid),
            },
        },
    )

    verplicht_programma = await _get_object(ctx.session, "verplicht_programma", 2)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == str(verplicht_programma.id)
    assert body["object_id"] == 2
    assert verplicht_programma.title == "New verplicht programma - title"
    assert verplicht_programma.description == "New verplicht programma - description"
