import uuid
from datetime import UTC, datetime
from typing import Annotated, Any

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.publications.dependencies import depends_publication
from app.api.domains.publications.repositories.publication_template_repository import PublicationTemplateRepository
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.permissions import Permissions
from app.api.types import ResponseOK
from app.core.tables.publications import PublicationTable, PublicationTemplateTable
from app.core.tables.users import UsersTable


class PublicationEdit(BaseModel):
    template_id: uuid.UUID | None = None


@inject
async def post_edit_publication_endpoint(
    user: Annotated[
        UsersTable,
        Depends(
            depends_current_user_with_permission_curried(
                Permissions.publication_can_edit_publication,
            )
        ),
    ],
    publication: Annotated[PublicationTable, Depends(depends_publication)],
    template_repository: Annotated[
        PublicationTemplateRepository, Depends(Provide[ApiContainer.publication.template_repository])
    ],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    object_in: PublicationEdit,
) -> ResponseOK:
    if not publication.module.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "This module is not active")

    changes: dict[str, Any] = object_in.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nothing to update")

    if object_in.template_id is not None:
        await _guard_template(session, template_repository, publication.document_type, object_in.template_id)

    for key, value in changes.items():
        setattr(publication, key, value)

    publication.modified_by_id = user.id
    publication.modified_date = datetime.now(UTC)

    session.add(publication)
    await session.flush()
    await session.commit()

    return ResponseOK(message="OK")


async def _guard_template(
    session: AsyncSession,
    template_repository: PublicationTemplateRepository,
    document_type: str,
    template_id: uuid.UUID,
) -> None:
    template: PublicationTemplateTable | None = await template_repository.get_by_id(session, template_id)
    if template is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template niet gevonden")
    if not template.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template is gesloten")
    if template.document_type != document_type:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template hoort niet bij dit document type")
