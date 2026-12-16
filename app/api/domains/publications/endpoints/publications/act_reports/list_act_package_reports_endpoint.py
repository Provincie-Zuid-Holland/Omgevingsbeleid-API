import uuid
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session, depends_simple_pagination
from app.api.domains.publications.repositories.publication_act_package_repository import (
    PublicationActPackageRepository,
)
from app.api.domains.publications.repositories.publication_act_report_repository import PublicationActReportRepository
from app.api.domains.publications.services.act_package.report import ActPackageReportParser
from app.api.domains.publications.types.api_input_data import ActFrbr
from app.api.domains.publications.types.enums import ReportStatusType
from app.api.domains.publications.types.lvbb_report import LvbbReport
from app.api.domains.publications.types.models import PublicationActPackageReportShort
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.permissions import Permissions
from app.api.utils.pagination import PagedResponse, PaginatedQueryResult, SimplePagination
from app.core.tables.publications import (
    PublicationActPackageReportTable,
    PublicationActPackageTable,
    PublicationActVersionTable,
)
from app.core.tables.users import UsersTable


class PublicationActPackageReportsResponse(PagedResponse[PublicationActPackageReportShort]):
    act_frbr: str | None = None


async def _get_act_frbr(
    session: AsyncSession,
    package_repository: PublicationActPackageRepository,
    act_package_id: uuid.UUID | None,
) -> ActFrbr | None:
    if act_package_id is None:
        return None

    act_package: PublicationActPackageTable | None = await package_repository.get_by_id(session, act_package_id)
    if act_package is None:
        return None

    act_version: PublicationActVersionTable | None = act_package.act_version
    if act_version is None:
        return None

    return ActFrbr(
        act_id=act_version.act.id,
        work_province_id=act_version.act.work_province_id,
        work_country=act_version.act.work_country,
        work_date=act_version.act.work_date,
        work_other=act_version.act.work_other,
        expression_language=act_version.expression_language,
        expression_date=act_version.expression_date,
        expression_version=act_version.expression_version,
    )


@inject
async def get_list_act_package_reports_endpoint(
    pagination: Annotated[SimplePagination, Depends(depends_simple_pagination)],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    report_repository: Annotated[
        PublicationActReportRepository, Depends(Provide[ApiContainer.publication.act_report_repository])
    ],
    package_repository: Annotated[
        PublicationActPackageRepository, Depends(Provide[ApiContainer.publication.act_package_repository])
    ],
    act_package_report_parser: Annotated[
        ActPackageReportParser, Depends(Provide[ApiContainer.publication.act_package_report_parser])
    ],
    user: Annotated[
        UsersTable,
        Depends(
            depends_current_user_with_permission_curried(
                Permissions.publication_can_view_publication_act_package_report,
            )
        ),
    ],
    act_package_id: uuid.UUID | None = None,
    report_status: ReportStatusType | None = None,
) -> PublicationActPackageReportsResponse:
    paginated_result: PaginatedQueryResult[PublicationActPackageReportTable] = await report_repository.get_with_filters(
        session=session,
        act_package_id=act_package_id,
        report_status=report_status,
        offset=pagination.offset,
        limit=pagination.limit,
    )

    results: list[PublicationActPackageReportShort] = []
    for result in paginated_result.items:
        report_summary: list[str] = []
        if result.source_document:
            report: LvbbReport = act_package_report_parser.parse(result.source_document)
            for melding in report.verslag.meldingen:
                report_summary.append(f"code: {melding.code}")
                report_summary.append(f"beschrijving: {melding.beschrijving}")
                for u in melding.metadata:
                    report_summary.append(f"{u.property}: {u.value}")

        report_short: PublicationActPackageReportShort = PublicationActPackageReportShort.model_validate(result)
        report_short.report_summary = report_summary
        results.append(report_short)

    act_frbr: ActFrbr | None = await _get_act_frbr(session, package_repository, act_package_id)

    return PublicationActPackageReportsResponse(
        total=paginated_result.total_count,
        offset=pagination.offset,
        limit=pagination.limit,
        results=results,
        act_frbr=act_frbr.get_work() if act_frbr else None,
    )
