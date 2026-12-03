import uuid
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session, depends_simple_pagination
from app.api.domains.publications.repositories.publication_act_report_repository import PublicationActReportRepository
from app.api.domains.publications.types.enums import ReportStatusType
from app.api.domains.publications.types.models import PublicationActPackageReportShort
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.permissions import Permissions
from app.api.utils.pagination import PagedResponse, SimplePagination
from app.core.tables.users import UsersTable


@inject
async def get_list_act_package_reports_endpoint(
    pagination: Annotated[SimplePagination, Depends(depends_simple_pagination)],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    report_repository: Annotated[
        PublicationActReportRepository, Depends(Provide[ApiContainer.publication.act_report_repository])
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
) -> PagedResponse[PublicationActPackageReportShort]:
    paginated_result = await report_repository.get_with_filters(
        session=session,
        act_package_id=act_package_id,
        report_status=report_status,
        offset=pagination.offset,
        limit=pagination.limit,
    )

    results: list[PublicationActPackageReportShort] = [
        PublicationActPackageReportShort.model_validate(r) for r in paginated_result.items
    ]

    return PagedResponse[PublicationActPackageReportShort](
        total=paginated_result.total_count,
        offset=pagination.offset,
        limit=pagination.limit,
        results=results,
    )
