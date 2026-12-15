from typing import Annotated

import anyio
from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from fastapi.responses import Response
from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.api_container import ApiContainer
from app.api.dependencies import depends_db_session
from app.api.domains.publications.dependencies import depends_publication_version
from app.api.domains.publications.exceptions import DSOConfigurationException, DSORenvooiException
from app.api.domains.publications.services.act_package.act_package_builder import ActPackageBuilder
from app.api.domains.publications.services.act_package.act_package_builder_factory import ActPackageBuilderFactory
from app.api.domains.publications.services.pdf_export_service import (
    PdfExportError,
    PdfExportService,
    PdfExportUnavailableError,
)
from app.api.domains.publications.services.publication_version_validator import PublicationVersionValidator
from app.api.domains.publications.services.validate_publication.validate_publication_service import (
    ValidatePublicationException,
)
from app.api.domains.publications.types.enums import MutationStrategy, PackageType
from app.api.domains.publications.types.zip import ZipData
from app.api.domains.users.dependencies import depends_current_user_with_permission_curried
from app.api.exceptions import LoggedHttpException
from app.api.permissions import Permissions
from app.core.tables.publications import PublicationVersionTable
from app.core.tables.users import UsersTable


class PublicationPackagePdf(BaseModel):
    mutation_strategy: MutationStrategy | None = None


PDF_FILENAME_SUFFIXES: dict[MutationStrategy, str] = {
    MutationStrategy.RENVOOI: "renvooi",
    MutationStrategy.REPLACE: "geconsolideerd",
}


@inject
async def post_create_version_pdf_endpoint(
    version: Annotated[PublicationVersionTable, Depends(depends_publication_version)],
    validator: Annotated[PublicationVersionValidator, Depends(Provide[ApiContainer.publication.version_validator])],
    user: Annotated[
        UsersTable,
        Depends(
            depends_current_user_with_permission_curried(
                Permissions.publication_can_create_publication_act_package,
            )
        ),
    ],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    package_builder_factory: Annotated[
        ActPackageBuilderFactory, Depends(Provide[ApiContainer.publication.act_package_builder_factory])
    ],
    pdf_export_service: Annotated[PdfExportService, Depends(Provide[ApiContainer.publication.pdf_export_service])],
    object_in: PublicationPackagePdf,
) -> Response:
    _guard_publication(validator, version)

    try:
        await pdf_export_service.healthcheck(version.publication.environment.code or "")
    except PdfExportUnavailableError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, e.msg)

    try:
        package_builder: ActPackageBuilder = await package_builder_factory.create_builder(
            session,
            version,
            PackageType.VALIDATION,
            overwrite_mutation_strategy=object_in.mutation_strategy,
        )
        # Building the DSO package is CPU heavy, so it runs in a worker thread
        await anyio.to_thread.run_sync(package_builder.build_publication_files)
        zip_data: ZipData = await anyio.to_thread.run_sync(package_builder.zip_files)

        pdf_content: bytes = await pdf_export_service.create_pdf(
            version.publication.environment.code or "",
            zip_data,
        )

        mutation_strategy: MutationStrategy = object_in.mutation_strategy or MutationStrategy(version.mutation_strategy)
        filename: str = f"{zip_data.filename.removesuffix('.zip')}-{PDF_FILENAME_SUFFIXES[mutation_strategy]}.pdf"
        response = Response(
            content=pdf_content,
            media_type="application/pdf",
            headers={
                "Access-Control-Expose-Headers": "Content-Disposition",
                "Content-Disposition": f"attachment; filename={filename}",
            },
        )

        return response

    except HTTPException:
        # This is already correctly formatted
        raise
    except ValidationError as e:
        raise HTTPException(441, e.errors())
    except DSOConfigurationException as e:
        raise LoggedHttpException(status_code=442, detail=e.message)
    except DSORenvooiException as e:
        raise LoggedHttpException(status_code=443, detail=e.message, log_message=e.internal_error)
    except ValidatePublicationException as e:
        raise LoggedHttpException(status_code=444, detail=e.dump_errors(), log_message=e.dump_errors())
    except PdfExportError as e:
        raise LoggedHttpException(status_code=444, detail=e.msg)
    except Exception:
        # We do not know what to except here
        # This will result in a 500 server error
        raise


def _guard_publication(
    validator: PublicationVersionValidator,
    version: PublicationVersionTable,
) -> None:
    if not version.publication.module.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "This module is not active")

    errors: list[ErrorDetails] = validator.get_errors(version)
    if len(errors) != 0:
        raise HTTPException(status.HTTP_409_CONFLICT, errors)
