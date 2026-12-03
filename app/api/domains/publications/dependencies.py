import uuid
from typing import Annotated

from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.publications.repositories.publication_act_package_repository import PublicationActPackageRepository
from app.api.domains.publications.repositories.publication_act_report_repository import PublicationActReportRepository
from app.api.domains.publications.repositories.publication_act_repository import PublicationActRepository
from app.api.domains.publications.repositories.publication_announcement_package_repository import (
    PublicationAnnouncementPackageRepository,
)
from app.api.domains.publications.repositories.publication_announcement_report_repository import (
    PublicationAnnouncementReportRepository,
)
from app.api.domains.publications.repositories.publication_announcement_repository import (
    PublicationAnnouncementRepository,
)
from app.api.domains.publications.repositories.publication_environment_repository import (
    PublicationEnvironmentRepository,
)
from app.api.domains.publications.repositories.publication_repository import PublicationRepository
from app.api.domains.publications.repositories.publication_template_repository import PublicationTemplateRepository
from app.api.domains.publications.repositories.publication_version_attachment_repository import (
    PublicationVersionAttachmentRepository,
)
from app.api.domains.publications.repositories.publication_version_repository import PublicationVersionRepository
from app.api.domains.publications.repositories.publication_zip_repository import PublicationZipRepository
from app.core.tables.publications import (
    PublicationActPackageReportTable,
    PublicationActPackageTable,
    PublicationActTable,
    PublicationAnnouncementPackageReportTable,
    PublicationAnnouncementPackageTable,
    PublicationAnnouncementTable,
    PublicationEnvironmentTable,
    PublicationPackageZipTable,
    PublicationTable,
    PublicationTemplateTable,
    PublicationVersionAttachmentTable,
    PublicationVersionTable,
)


@inject
async def depends_publication_template(
    template_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationTemplateRepository, Depends(Provide[ApiContainer.publication.template_repository])
    ],
) -> PublicationTemplateTable:
    maybe_template: PublicationTemplateTable | None = await repository.get_by_id(session, template_id)
    if not maybe_template:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication template niet gevonden")
    return maybe_template


@inject
async def depends_publication(
    publication_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[PublicationRepository, Depends(Provide[ApiContainer.publication.publication_repository])],
) -> PublicationTable:
    maybe_publication: PublicationTable | None = await repository.get_by_id(session, publication_id)
    if not maybe_publication:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication niet gevonden")
    return maybe_publication


@inject
async def depends_publication_version(
    version_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[PublicationVersionRepository, Depends(Provide[ApiContainer.publication.version_repository])],
) -> PublicationVersionTable:
    maybe_version: PublicationVersionTable | None = await repository.get_by_id(session, version_id)
    if not maybe_version:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication version niet gevonden")
    if maybe_version.deleted_at:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication version is verwijderd")
    return maybe_version


@inject
async def depends_publication_version_attachment(
    attachment_id: int,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationVersionAttachmentRepository, Depends(Provide[ApiContainer.publication.version_attachment_repository])
    ],
) -> PublicationVersionAttachmentTable:
    maybe_attachment: PublicationVersionAttachmentTable | None = await repository.get_by_id(session, attachment_id)
    if not maybe_attachment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication attachment niet gevonden")
    return maybe_attachment


@inject
async def depends_publication_version_attachment_with_binary(
    attachment_id: int,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationVersionAttachmentRepository, Depends(Provide[ApiContainer.publication.version_attachment_repository])
    ],
) -> PublicationVersionAttachmentTable:
    maybe_attachment: PublicationVersionAttachmentTable | None = await repository.get_with_binary(
        session, attachment_id
    )
    if not maybe_attachment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication attachment niet gevonden")
    return maybe_attachment


@inject
async def depends_publication_act_package(
    act_package_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    package_repository: Annotated[
        PublicationActPackageRepository, Depends(Provide[ApiContainer.publication.act_package_repository])
    ],
) -> PublicationActPackageTable:
    package: PublicationActPackageTable | None = await package_repository.get_by_id(session, act_package_id)
    if package is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package not found")
    return package


@inject
async def depends_publication_announcement(
    announcement_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationAnnouncementRepository, Depends(Provide[ApiContainer.publication.announcement_repository])
    ],
) -> PublicationAnnouncementTable:
    maybe_announcement: PublicationAnnouncementTable | None = await repository.get_by_id(session, announcement_id)
    if not maybe_announcement:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication announcement niet gevonden")
    return maybe_announcement


@inject
async def depends_publication_announcement_package(
    announcement_package_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    package_repository: Annotated[
        PublicationAnnouncementPackageRepository,
        Depends(Provide[ApiContainer.publication.announcement_package_repository]),
    ],
) -> PublicationAnnouncementPackageTable:
    package: PublicationAnnouncementPackageTable | None = await package_repository.get_by_id(
        session, announcement_package_id
    )
    if package is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package not found")
    return package


@inject
async def depends_publication_announcement_report(
    announcement_report_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationAnnouncementReportRepository,
        Depends(Provide[ApiContainer.publication.announcement_report_repository]),
    ],
) -> PublicationAnnouncementPackageReportTable:
    report: PublicationAnnouncementPackageReportTable | None = await repository.get_by_id(
        session, announcement_report_id
    )
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package report not found")
    return report


@inject
async def depends_publication_zip_by_act_package(
    act_package_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[PublicationZipRepository, Depends(Provide[ApiContainer.publication.zip_repository])],
) -> PublicationPackageZipTable:
    package_zip: PublicationPackageZipTable | None = await repository.get_by_act_package_id(session, act_package_id)
    if package_zip is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package Zip not found")
    return package_zip


@inject
async def depends_publication_zip_by_announcement_package(
    announcement_package_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[PublicationZipRepository, Depends(Provide[ApiContainer.publication.zip_repository])],
) -> PublicationPackageZipTable:
    package_zip: PublicationPackageZipTable | None = await repository.get_by_announcement_package_id(
        session,
        announcement_package_id,
    )
    if package_zip is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package Zip not found")
    return package_zip


@inject
async def depends_publication_act_report(
    act_report_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationActReportRepository, Depends(Provide[ApiContainer.publication.act_report_repository])
    ],
) -> PublicationActPackageReportTable:
    report: PublicationActPackageReportTable | None = await repository.get_by_id(session, act_report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Package report not found")
    return report


@inject
async def depends_publication_environment(
    environment_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[
        PublicationEnvironmentRepository, Depends(Provide[ApiContainer.publication.environment_repository])
    ],
) -> PublicationEnvironmentTable:
    maybe_environment: PublicationEnvironmentTable | None = await repository.get_by_id(session, environment_id)
    if not maybe_environment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publication environment niet gevonden")
    return maybe_environment


@inject
async def depends_publication_act(
    act_id: int,
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    repository: Annotated[PublicationActRepository, Depends(Provide[ApiContainer.publication.act_repository])],
) -> PublicationActTable:
    maybe_act: PublicationActTable | None = await repository.get_by_id(session, act_id)
    if not maybe_act:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publicatie regeling niet gevonden")
    return maybe_act


async def depends_publication_act_active(
    act: Annotated[PublicationActTable, Depends(depends_publication_act)],
) -> PublicationActTable:
    if not act.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Publicatie regeling is gesloten")
    return act
