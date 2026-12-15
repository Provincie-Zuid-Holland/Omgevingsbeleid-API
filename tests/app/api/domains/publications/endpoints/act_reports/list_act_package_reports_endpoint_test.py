import httpx2

from tests.conftest import Context
from tests.fixtures.internal.spec.publications import PublicationActPackageReportSpec, PublicationActPackageSpec
from tests.fixtures.internal.types import Ref

REPORT_KEYS: list[str] = [
    "act_report_visie_publication_failed",
    "act_report_visie_publication_ok",
    "act_report_visie_validation_ok",
]


def _package_uuid(ctx: Context, key: str) -> str:
    return str(ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, key)))


def _report_uuid(ctx: Context, key: str) -> str:
    return str(ctx.f.primary_key_uuid(Ref(PublicationActPackageReportSpec, key)))


async def test_lists_reports_newest_first(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await beheerder.get("/publication-act-reports")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 3
    assert [r["id"] for r in body["results"]] == [_report_uuid(ctx, k) for k in REPORT_KEYS]
    assert body["act_frbr"] is None


async def test_filters_on_act_package_and_returns_act_frbr(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await beheerder.get(
        "/publication-act-reports", params={"act_package_id": _package_uuid(ctx, "act_package_visie_publication")}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 2
    assert [r["id"] for r in body["results"]] == [
        _report_uuid(ctx, "act_report_visie_publication_failed"),
        _report_uuid(ctx, "act_report_visie_publication_ok"),
    ]
    assert body["act_frbr"] == "/akn/nl/act/pv00/2025/omgevingsvisie-1"


async def test_filters_on_report_status(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await beheerder.get("/publication-act-reports", params={"report_status": "failed"})

    assert response.status_code == 200, response.text
    body = response.json()
    assert [r["id"] for r in body["results"]] == [_report_uuid(ctx, "act_report_visie_publication_failed")]
    assert body["results"][0]["report_status"] == "failed"
