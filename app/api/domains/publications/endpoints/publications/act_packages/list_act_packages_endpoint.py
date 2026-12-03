import uuid
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session, depends_optional_sorted_pagination
from app.api.domains.publications.repositories.publication_act_package_repository import PublicationActPackageRepository
from app.api.domains.publications.types.enums import PackageType
from app.api.domains.publications.types.models import PublicationActPackage
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.endpoint import BaseEndpointContext
from app.api.permissions import Permissions
from app.api.utils.pagination import OptionalSortedPagination, OrderConfig, PagedResponse, Sort, SortedPagination
from app.core.tables.users import UsersTable


class ListActPackagesEndpointContext(BaseEndpointContext):
    order_config: OrderConfig


@inject
async def get_list_act_packages_endpoint(
    optional_pagination: Annotated[OptionalSortedPagination, Depends(depends_optional_sorted_pagination)],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    package_repository: Annotated[
        PublicationActPackageRepository, Depends(Provide[ApiContainer.publication.act_package_repository])
    ],
    user: Annotated[
        UsersTable,
        Depends(
            depends_current_user_with_permission_curried(
                Permissions.publication_can_view_publication_act_package,
            )
        ),
    ],
    context: Annotated[ListActPackagesEndpointContext, Depends()],
    version_id: uuid.UUID | None = None,
    package_type: PackageType | None = None,
) -> PagedResponse[PublicationActPackage]:
    sort: Sort = context.order_config.get_sort(optional_pagination.sort)
    pagination: SortedPagination = optional_pagination.with_sort(sort)

    paginated_result = await package_repository.get_with_filters(
        session=session,
        version_id=version_id,
        package_type=package_type,
        pagination=pagination,
    )

    results: list[PublicationActPackage] = [PublicationActPackage.model_validate(r) for r in paginated_result.items]

    return PagedResponse[PublicationActPackage](
        total=paginated_result.total_count,
        offset=pagination.offset,
        limit=pagination.limit,
        results=results,
    )
