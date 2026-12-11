import uuid

import httpx2

from tests.conftest import Context
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


async def test_lists_all_statuses_of_the_module(beheerder: httpx2.AsyncClient, ctx: Context):
    beheerder_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "beheerder"))
    module_id = 1

    response = await beheerder.get(f"/modules/{module_id}/status")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body == [
        {
            "id": 1,
            "module_id": module_id,
            "status": "Niet-Actief",
            "created_date": "2025-06-01T00:00:00",
            "created_by_id": str(beheerder_uuid),
        },
        {
            "id": 2,
            "module_id": module_id,
            "status": "Ontwerp GS Concept",
            "created_date": "2025-06-01T01:00:00",
            "created_by_id": str(beheerder_uuid),
        },
        {
            "id": 3,
            "module_id": module_id,
            "status": "Ter Inzage",
            "created_date": "2025-06-01T04:00:00",
            "created_by_id": str(beheerder_uuid),
        },
    ]


async def test_lists_the_new_status_after_patching(beheerder: httpx2.AsyncClient):
    response = await beheerder.get("/modules/7/status")
    body = response.json()
    assert len(body) == 2

    response = await beheerder.patch("/modules/7/status", json={"status": "Ontwerp GS"})
    assert response.status_code == 200, response.text

    response = await beheerder.get("/modules/7/status")

    assert response.status_code == 200, response.text
    body = response.json()
    assert [s["status"] for s in body] == [
        "Niet-Actief",
        "Ontwerp GS Concept",
        "Ontwerp GS",
    ]
