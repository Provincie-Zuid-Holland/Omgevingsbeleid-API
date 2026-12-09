from typing import Annotated

import requests
from dependency_injector.wiring import Provide, inject
from fastapi import Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ValidationError
from pydantic_core import ErrorDetails
from sqlalchemy.orm import Session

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
    Mutation: MutationStrategy | None = None


PDF_FILENAME_SUFFIXES: dict[MutationStrategy, str] = {
    MutationStrategy.RENVOOI: "renvooi",
    MutationStrategy.REPLACE: "geconsolideerd",
}


@inject
def post_create_version_pdf_endpoint(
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
    session: Annotated[Session, Depends(depends_db_session)],
    package_builder_factory: Annotated[
        ActPackageBuilderFactory, Depends(Provide[ApiContainer.publication.act_package_builder_factory])
    ],
    pdf_export_service: Annotated[PdfExportService, Depends(Provide[ApiContainer.publication.pdf_export_service])],
    object_in: PublicationPackagePdf,
) -> StreamingResponse:
    _guard_publication(validator, version)

    try:
        pdf_export_service.healthcheck(version.Publication.Environment.Code or "")
    except PdfExportUnavailableError as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, e.msg)

    try:
        package_builder: ActPackageBuilder = package_builder_factory.create_builder(
            session,
            version,
            PackageType.VALIDATION,
            overwrite_mutation_strategy=object_in.Mutation,
        )
        package_builder.build_publication_files()
        zip_data: ZipData = package_builder.zip_files()

        pdf_response: requests.Response = pdf_export_service.create_pdf(
            version.Publication.Environment.Code or "",
            zip_data,
        )

        mutation_strategy: MutationStrategy = object_in.Mutation or MutationStrategy(version.Mutation_Strategy)
        filename: str = f"{zip_data.Filename.removesuffix('.zip')}-{PDF_FILENAME_SUFFIXES[mutation_strategy]}.pdf"
        response = StreamingResponse(
            pdf_response.iter_content(chunk_size=1024),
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
    if not version.Publication.Module.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, "This module is not active")

    errors: list[ErrorDetails] = validator.get_errors(version)
    if len(errors) != 0:
        raise HTTPException(status.HTTP_409_CONFLICT, errors)
