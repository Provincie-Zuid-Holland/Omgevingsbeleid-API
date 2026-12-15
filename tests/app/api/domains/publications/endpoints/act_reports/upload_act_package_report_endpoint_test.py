import re
import uuid

import httpx2
from sqlalchemy import func, select

from app.core.tables.publications import (
    PublicationActPackageReportTable,
    PublicationActPackageTable,
    PublicationEnvironmentStateTable,
    PublicationEnvironmentTable,
    PublicationVersionTable,
)
from tests.conftest import Context
from tests.fixtures.internal.spec.publications import (
    PublicationActPackageSpec,
    PublicationEnvironmentSpec,
    PublicationEnvironmentStateSpec,
    PublicationVersionSpec,
)
from tests.fixtures.internal.spec.publications.package_report_file import FILES_DIR
from tests.fixtures.internal.types import Ref


async def _package(ctx: Context) -> PublicationActPackageTable:
    package = await ctx.session.get(
        PublicationActPackageTable,
        ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, "act_package_stateful_publication")),
        populate_existing=True,
    )
    assert package
    return package


async def _report_file(ctx: Context, file_name: str) -> tuple[str, tuple[str, bytes, str]]:
    """The report file with its idLevering set to the delivery id of the seeded package."""
    package = await _package(ctx)
    content: str = (FILES_DIR / file_name).read_text()
    content = re.sub(r"<lvbb:idLevering>[^<]*<", f"<lvbb:idLevering>{package.delivery_id}<", content)
    return ("uploaded_files", (file_name, content.encode(), "application/xml"))


async def _upload(client: httpx2.AsyncClient, ctx: Context, *file_names: str) -> httpx2.Response:
    package_uuid = ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, "act_package_stateful_publication"))
    files = [await _report_file(ctx, f) for f in file_names]
    return await client.post(f"/publication-act-packages/{package_uuid}/report", files=files)


async def _report_count(ctx: Context) -> int:
    package_uuid = ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, "act_package_stateful_publication"))
    count = await ctx.session.scalar(
        select(func.count()).filter(PublicationActPackageReportTable.act_package_id == package_uuid)
    )
    return count or 0


async def test_valid_report_activates_state_and_completes_version(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await _upload(beheerder, ctx, "publication-ok.xml")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "valid", "duplicate_count": 0}

    package = await _package(ctx)
    assert package.report_status == "valid"

    state = await ctx.session.get(
        PublicationEnvironmentStateTable,
        ctx.f.primary_key_uuid(Ref(PublicationEnvironmentStateSpec, "environment_state_stateful_new")),
        populate_existing=True,
    )
    assert state
    assert state.is_activated is True
    assert state.activated_datetime is not None

    environment = await ctx.session.get(
        PublicationEnvironmentTable,
        ctx.f.primary_key_uuid(Ref(PublicationEnvironmentSpec, "publication_environment_stateful")),
        populate_existing=True,
    )
    assert environment
    assert environment.active_state_id == state.id
    assert environment.is_locked is False

    version = await ctx.session.get(
        PublicationVersionTable,
        ctx.f.primary_key_uuid(Ref(PublicationVersionSpec, "publication_version_module_1_visie_stateful")),
        populate_existing=True,
    )
    assert version
    assert version.is_locked is True
    assert version.status == "completed"

    report = await ctx.session.scalar(
        select(PublicationActPackageReportTable).filter(PublicationActPackageReportTable.act_package_id == package.id)
    )
    assert report
    assert report.filename == "publication-ok.xml"
    assert report.report_status == "valid"
    assert report.main_outcome == "succes"
    assert report.sub_outcome == "gepubliceerd"
    assert report.sub_delivery_id == package.delivery_id


async def test_failed_report_unlocks_environment_and_fails_version(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await _upload(beheerder, ctx, "publication-failed.xml")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "failed", "duplicate_count": 0}

    state = await ctx.session.get(
        PublicationEnvironmentStateTable,
        ctx.f.primary_key_uuid(Ref(PublicationEnvironmentStateSpec, "environment_state_stateful_new")),
        populate_existing=True,
    )
    assert state
    assert state.is_activated is False

    environment = await ctx.session.get(
        PublicationEnvironmentTable,
        ctx.f.primary_key_uuid(Ref(PublicationEnvironmentSpec, "publication_environment_stateful")),
        populate_existing=True,
    )
    assert environment
    assert environment.active_state_id is None
    assert environment.is_locked is False

    version = await ctx.session.get(
        PublicationVersionTable,
        ctx.f.primary_key_uuid(Ref(PublicationVersionSpec, "publication_version_module_1_visie_stateful")),
        populate_existing=True,
    )
    assert version
    assert version.is_locked is False
    assert version.status == "publication_failed"


async def test_report_without_outcome_keeps_package_pending(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await _upload(beheerder, ctx, "validation-in-progress.xml")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "pending", "duplicate_count": 0}
    assert await _report_count(ctx) == 1

    environment = await ctx.session.get(
        PublicationEnvironmentTable,
        ctx.f.primary_key_uuid(Ref(PublicationEnvironmentSpec, "publication_environment_stateful")),
        populate_existing=True,
    )
    assert environment
    assert environment.is_locked is True


async def test_multiple_files_conclude_on_the_outcome(beheerder: httpx2.AsyncClient, ctx: Context):
    response = await _upload(beheerder, ctx, "validation-in-progress.xml", "publication-ok.xml")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "valid", "duplicate_count": 0}
    assert await _report_count(ctx) == 2


async def test_skips_already_uploaded_filename(beheerder: httpx2.AsyncClient, ctx: Context):
    await _upload(beheerder, ctx, "validation-in-progress.xml")

    response = await _upload(beheerder, ctx, "validation-in-progress.xml")

    assert response.status_code == 200, response.text
    assert response.json() == {"status": "pending", "duplicate_count": 1}
    assert await _report_count(ctx) == 1


async def test_rejects_report_for_other_delivery(beheerder: httpx2.AsyncClient, ctx: Context):
    package_uuid = ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, "act_package_stateful_publication"))
    content: bytes = (FILES_DIR / "publication-ok.xml").read_bytes()

    response = await beheerder.post(
        f"/publication-act-packages/{package_uuid}/report",
        files=[("uploaded_files", ("publication-ok.xml", content, "application/xml"))],
    )

    assert response.status_code == 400, response.text
    assert response.json()["detail"] == "Report idLevering does not match publication package UUID"
    assert await _report_count(ctx) == 0


async def test_rejects_invalid_file(beheerder: httpx2.AsyncClient, ctx: Context):
    package_uuid = ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, "act_package_stateful_publication"))

    response = await beheerder.post(
        f"/publication-act-packages/{package_uuid}/report",
        files=[("uploaded_files", ("broken.xml", b"<not-a-report/>", "application/xml"))],
    )

    assert response.status_code == 400, response.text
    assert response.json()["detail"] == "Invalid file uploaded for filename: broken.xml"
    assert await _report_count(ctx) == 0


async def test_rejects_stateless_environment(beheerder: httpx2.AsyncClient, ctx: Context):
    package_uuid = ctx.f.primary_key_uuid(Ref(PublicationActPackageSpec, "act_package_visie_publication"))
    content: bytes = (FILES_DIR / "publication-ok.xml").read_bytes()

    response = await beheerder.post(
        f"/publication-act-packages/{package_uuid}/report",
        files=[("uploaded_files", ("publication-ok.xml", content, "application/xml"))],
    )

    assert response.status_code == 400, response.text
    assert response.json()["detail"] == "Can not upload packages for stateless environment"


async def test_unknown_package_returns_404(beheerder: httpx2.AsyncClient):
    response = await beheerder.post(
        f"/publication-act-packages/{uuid.uuid4()}/report",
        files=[("uploaded_files", ("publication-ok.xml", b"<x/>", "application/xml"))],
    )

    assert response.status_code == 404, response.text
    assert response.json()["detail"] == "Package not found"
