import uuid

import pytest
from fastapi.testclient import TestClient

from tests.conftest import Context
from tests.fixtures.internal.spec.objects import BeleidsdoelSpec, GebiedSpec, MaatregelSpec
from tests.fixtures.internal.spec.user_spec import UserSpec
from tests.fixtures.internal.types import Ref


def test_lists_latest_valid_version_per_lineage(client: TestClient):
    response = client.get("/objects/valid")
    assert response.status_code == 200, response.text

    body = response.json()
    assert body["total"] == 19
    assert len(body["results"]) == 19

    first = body["results"][0]
    assert set(first.keys()) == {"Object_Type", "ObjectStatics", "Model"}


@pytest.mark.parametrize(
    "object_types, expected_total",
    [
        pytest.param(["maatregel"], 5, id="maatregel"),
        pytest.param(["beleidsdoel"], 3, id="beleidsdoel"),
        pytest.param(["beleidsdoel", "beleidskeuze"], 7, id="beleidsdoel+beleidskeuze"),
    ],
)
def test_object_types_filter(client: TestClient, object_types: list[str], expected_total: int):
    query = "&".join(f"object_types={t}" for t in object_types)
    body = client.get(f"/objects/valid?{query}").json()
    assert body["total"] == expected_total
    assert {r["Object_Type"] for r in body["results"]} == set(object_types)


def test_unknown_object_type_returns_400(client: TestClient):
    response = client.get("/objects/valid?object_types=invalid")
    assert response.status_code == 400
    assert "Invalid object type" in response.json()["detail"]


def test_pagination_limits_results_but_not_total(client: TestClient):
    body = client.get("/objects/valid?limit=5&offset=0").json()
    assert body["total"] == 19
    assert body["limit"] == 5
    assert len(body["results"]) == 5

    last_page = client.get("/objects/valid?limit=5&offset=15").json()
    assert last_page["offset"] == 15
    assert len(last_page["results"]) == 4


@pytest.mark.parametrize(
    "sort_order, reverse",
    [
        pytest.param("ASC", False, id="asc"),
        pytest.param("DESC", True, id="desc"),
    ],
)
def test_sort_by_object_id(client: TestClient, sort_order: str, reverse: bool):
    body = client.get(f"/objects/valid?sort_column=Object_ID&sort_order={sort_order}").json()
    ids = [r["Model"]["Object_ID"] for r in body["results"]]
    assert ids == sorted(ids, reverse=reverse)


def test_future_validity_version_is_skipped(client: TestClient, ctx: Context):
    # beleidsdoel-3 has a newer 2099 version; the latest valid (March) one must win.
    expected = ctx.f.find(Ref(BeleidsdoelSpec, "beleidsdoel_3_latest_valid")).spec
    body = client.get("/objects/valid?object_types=beleidsdoel").json()
    bd3 = next(r for r in body["results"] if r["Model"]["Object_ID"] == 3)
    assert bd3["Model"]["UUID"] == str(expected.UUID)


@pytest.mark.parametrize(
    "object_type, expired_ref",
    [
        pytest.param("maatregel", Ref(MaatregelSpec, "maatregel_6_past_end_validity"), id="maatregel-6"),
        pytest.param("gebied", Ref(GebiedSpec, "gebied_4_past_end_validity"), id="gebied-4"),
    ],
)
def test_past_end_validity_is_excluded(client: TestClient, ctx: Context, object_type: str, expired_ref: Ref):
    expired_uuid: uuid.UUID = ctx.f.primary_key_uuid(expired_ref)
    body = client.get(f"/objects/valid?object_types={object_type}").json()
    assert str(expired_uuid) not in {r["Model"]["UUID"] for r in body["results"]}


def test_owner_uuid_filters_across_static_owner_columns(client: TestClient, ctx: Context):
    owner_uuid: uuid.UUID = ctx.f.primary_key_uuid(Ref(UserSpec, "owner_1"))
    body = client.get(f"/objects/valid?owner_uuid={owner_uuid}").json()
    found_results = sorted((r["Object_Type"], r["Model"]["Object_ID"]) for r in body["results"])

    assert body["total"] == 3
    assert found_results == [("beleidsdoel", 1), ("beleidskeuze", 1), ("maatregel", 1)]


def test_owner_uuid_without_matches_returns_empty(client: TestClient):
    unknown = uuid.UUID("00000000-0000-0000-0000-00000000dead")
    body = client.get(f"/objects/valid?owner_uuid={unknown}").json()
    assert body["total"] == 0
    assert body["results"] == []
