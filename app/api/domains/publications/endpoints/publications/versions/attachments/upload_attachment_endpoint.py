import uuid
from datetime import UTC, datetime
from typing import Annotated

import anyio
from dependency_injector.wiring import Provide, inject
from fastapi import Depends, File, Form, HTTPException, UploadFile, status
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.others.services import PdfMetaService
from app.api.domains.others.types import FileData
from app.api.domains.publications.dependencies import depends_publication_version
from app.api.domains.publications.repositories.publication_storage_file_repository import (
    PublicationStorageFileRepository,
)
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.permissions import Permissions
from app.core.tables.publications import (
    PublicationStorageFileTable,
    PublicationVersionAttachmentTable,
    PublicationVersionTable,
)
from app.core.tables.users import UsersTable


class UploadAttachmentResponse(BaseModel):
    id: int


@inject
async def post_upload_attachment_endpoint(
    version: Annotated[PublicationVersionTable, Depends(depends_publication_version)],
    user: Annotated[
        UsersTable,
        Depends(
            depends_current_user_with_permission_curried(
                Permissions.publication_can_upload_publication_version_attachment,
            )
        ),
    ],
    publication_storage_file_repository: Annotated[
        PublicationStorageFileRepository, Depends(Provide[ApiContainer.publication.publication_storage_file_repository])
    ],
    pdf_meta_service: Annotated[PdfMetaService, Depends(Provide[ApiContainer.pdf_meta_service])],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    title: Annotated[str, Form()],
    uploaded_file: Annotated[UploadFile, File()],
    ignore_report: Annotated[bool, Form()],
) -> UploadAttachmentResponse:
    _guard_upload(version, uploaded_file)

    file_data: FileData = FileData(file_in=uploaded_file, binary=await uploaded_file.read())

    if not ignore_report:
        pdf_meta_report = await anyio.to_thread.run_sync(pdf_meta_service.report_banned_meta, file_data.get_binary())
        if len(pdf_meta_report) > 0:
            raise HTTPException(434, detail=jsonable_encoder(pdf_meta_report))

    timepoint: datetime = datetime.now(UTC)

    file_table: PublicationStorageFileTable = await _store_file(
        session,
        publication_storage_file_repository,
        timepoint,
        user.id,
        file_data,
    )
    session.add(file_table)
    await session.flush()

    attachment = PublicationVersionAttachmentTable(
        publication_version_id=version.id,
        file_id=file_table.id,
        filename=file_data.normalize_filename(),
        title=title,
        created_date=timepoint,
        created_by_id=user.id,
        modified_date=timepoint,
        modified_by_id=user.id,
    )
    session.add(attachment)
    await session.flush()
    await session.commit()

    response: UploadAttachmentResponse = UploadAttachmentResponse(id=attachment.id)
    return response


def _guard_upload(version: PublicationVersionTable, uploaded_file: UploadFile):
    if not version.publication.act.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "This act can no longer be used")
    if version.is_locked:
        raise HTTPException(status.HTTP_409_CONFLICT, "This publication version is locked")
    if uploaded_file.file is None or uploaded_file.filename is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No file uploaded.")
    if uploaded_file.content_type != "application/pdf":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unsupported file type, expected a PDF.")


async def _store_file(
    session: AsyncSession,
    repository: PublicationStorageFileRepository,
    timepoint: datetime,
    user_uuid: uuid.UUID,
    file_data: FileData,
) -> PublicationStorageFileTable:
    existing_file_table: PublicationStorageFileTable | None = await repository.get_by_checksum(
        session,
        file_data.get_checksum(),
    )
    if existing_file_table is not None:
        return existing_file_table

    file_table: PublicationStorageFileTable = PublicationStorageFileTable(
        id=uuid.uuid4(),
        lookup=file_data.get_lookup(),
        checksum=file_data.get_checksum(),
        filename=file_data.normalize_filename(),
        content_type=file_data.get_content_type() or "",
        size=file_data.get_size(),
        binary=file_data.get_binary(),
        created_date=timepoint,
        created_by_id=user_uuid,
    )
    return file_table
