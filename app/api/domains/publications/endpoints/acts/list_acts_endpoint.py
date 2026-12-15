import uuid
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session, depends_simple_pagination
from app.api.domains.publications.repositories.publication_act_repository import PublicationActRepository
from app.api.domains.publications.types.enums import DocumentType, ProcedureType
from app.api.domains.publications.types.models import PublicationActShort
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.permissions import Permissions
from app.api.utils.pagination import PagedResponse, SimplePagination
from app.core.tables.users import UsersTable


@inject
async def get_list_acts_endpoint(
    pagination: Annotated[SimplePagination, Depends(depends_simple_pagination)],
    user: Annotated[
        UsersTable,
        Depends(
            depends_current_user_with_permission_curried(
                Permissions.publication_can_view_publication_act,
            )
        ),
    ],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    act_repository: Annotated[PublicationActRepository, Depends(Provide[ApiContainer.publication.act_repository])],
    is_active: bool | None = None,
    environment_id: uuid.UUID | None = None,
    document_type: DocumentType | None = None,
    procedure_type: ProcedureType | None = None,
) -> PagedResponse[PublicationActShort]:
    paginated_result = await act_repository.get_with_filters(
        session=session,
        is_active=is_active,
        environment_id=environment_id,
        document_type=document_type,
        procedure_type=procedure_type,
        offset=pagination.offset,
        limit=pagination.limit,
    )

    results: list[PublicationActShort] = [PublicationActShort.model_validate(r) for r in paginated_result.items]

    return PagedResponse[PublicationActShort](
        total=paginated_result.total_count,
        offset=pagination.offset,
        limit=pagination.limit,
        results=results,
    )
