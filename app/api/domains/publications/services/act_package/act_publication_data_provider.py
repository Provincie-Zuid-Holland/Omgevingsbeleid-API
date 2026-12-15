from datetime import datetime

import dso.models as dso_models
from bs4 import BeautifulSoup
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.domains.publications.repositories.publication_aoj_repository import PublicationAOJRepository
from app.api.domains.publications.repositories.publication_version_attachment_repository import (
    PublicationVersionAttachmentRepository,
)
from app.api.domains.publications.services.act_package.documents_provider import PublicationDocumentsProvider
from app.api.domains.publications.services.act_package.publication_gebieden_provider import (
    GebiedenData,
    PublicationGebiedenProvider,
)
from app.api.domains.publications.services.act_package.publication_gebiedsaanwijzing_provider import (
    GebiedsaanwijzingData,
    PublicationGebiedsaanwijzingProvider,
)
from app.api.domains.publications.services.act_package.publication_gios_provider import (
    PublicationGeoData,
    PublicationGiosProviderFactory,
)
from app.api.domains.publications.services.assets.publication_asset_provider import PublicationAssetProvider
from app.api.domains.publications.services.publication_object_provider import PublicationObjectProvider
from app.api.domains.publications.services.template_parser import TemplateParser
from app.api.domains.publications.services.validate_publication.validate_publication_service import (
    ValidatePublicationError,
    validation_exception,
)
from app.api.domains.publications.types.api_input_data import ActFrbr, BillFrbr, PublicationData
from app.core.tables.publications import (
    PublicationAreaOfJurisdictionTable,
    PublicationVersionAttachmentTable,
    PublicationVersionTable,
)


class ActPublicationDataProvider:
    def __init__(
        self,
        publication_object_provider: PublicationObjectProvider,
        publication_asset_provider: PublicationAssetProvider,
        publication_gebiedsaanwijzingen_provider: PublicationGebiedsaanwijzingProvider,
        publication_gebieden_provider: PublicationGebiedenProvider,
        publication_gios_provider: PublicationGiosProviderFactory,
        publication_documents_provider: PublicationDocumentsProvider,
        publication_aoj_repository: PublicationAOJRepository,
        version_attachment_repository: PublicationVersionAttachmentRepository,
        template_parser: TemplateParser,
    ):
        self._publication_object_provider: PublicationObjectProvider = publication_object_provider
        self._publication_asset_provider: PublicationAssetProvider = publication_asset_provider
        self._publication_asset_provider: PublicationAssetProvider = publication_asset_provider
        self._publication_gebiedsaanwijzingen_provider: PublicationGebiedsaanwijzingProvider = (
            publication_gebiedsaanwijzingen_provider
        )
        self._publication_gebieden_provider: PublicationGebiedenProvider = publication_gebieden_provider
        self._publication_gios_provider: PublicationGiosProviderFactory = publication_gios_provider
        self._publication_documents_provider: PublicationDocumentsProvider = publication_documents_provider
        self._publication_aoj_repository: PublicationAOJRepository = publication_aoj_repository
        self._version_attachment_repository: PublicationVersionAttachmentRepository = version_attachment_repository
        self._template_parser: TemplateParser = template_parser

    async def fetch_data(
        self,
        session: AsyncSession,
        publication_version: PublicationVersionTable,
        bill_frbr: BillFrbr,
        act_frbr: ActFrbr,
    ) -> PublicationData:
        objects: list[dict] = await self._publication_object_provider.get_objects(session, publication_version)
        parsed_template = self._template_parser.get_parsed_template(
            publication_version.publication.template.text_template,
            objects,
        )
        all_object_codes = {o["code"] for o in objects}
        used_object_codes: set[str] = self._get_used_object_codes(parsed_template)
        used_objects: list[dict] = self._get_used_objects(objects, used_object_codes)
        assets: list[dict] = await self._publication_asset_provider.get_assets(session, used_objects)

        gebiedsaanwijzingen: dict[str, GebiedsaanwijzingData] = (
            self._publication_gebiedsaanwijzingen_provider.get_gebiedsaanwijzingen(
                objects,
                used_objects,
            )
        )
        gebieden_data: GebiedenData = self._publication_gebieden_provider.get_gebieden_data(
            objects,
            used_objects,
        )
        geo_data: PublicationGeoData = await self._publication_gios_provider.process(
            session,
            act_frbr,
            gebieden_data,
            gebiedsaanwijzingen,
        )

        documents: list[dict] = await self._publication_documents_provider.get_documents(
            session,
            act_frbr,
            objects,
            used_objects,
        )
        area_of_jurisdiction: dict = await self._get_aoj(session, publication_version.created_date)
        bill_attachments: list[dict] = await self._get_bill_attachments(session, publication_version, bill_frbr)

        result: PublicationData = PublicationData(
            all_object_codes=all_object_codes,
            all_objects=objects,
            used_object_codes=used_object_codes,
            used_objects=used_objects,
            documents=documents,
            assets=assets,
            gios=geo_data.gios,
            gebiedengroepen=geo_data.gebiedengroepen,
            gebiedsaanwijzingen=geo_data.gebiedsaanwijzingen,
            bill_attachments=bill_attachments,
            area_of_jurisdiction=area_of_jurisdiction,
            parsed_template=parsed_template,
        )
        return result

    def _get_used_object_codes(self, text_template: str) -> set[str]:
        soup = BeautifulSoup(text_template, "html.parser")
        objects = soup.find_all("object")
        codes: list[str] = [str(obj.get("code")) for obj in objects if obj.get("code")]
        result: set[str] = set(codes)
        return result

    def _get_used_objects(self, objects: list[dict], used_object_codes: set[str]) -> list[dict]:
        results: list[dict] = [o for o in objects if o["code"] in used_object_codes]
        return results

    async def _get_aoj(self, session: AsyncSession, before_datetime: datetime | None = None) -> dict:
        aoj: PublicationAreaOfJurisdictionTable | None = await self._publication_aoj_repository.get_latest(
            session,
            before_datetime,
        )
        if aoj is None:
            raise validation_exception(
                [
                    ValidatePublicationError(
                        rule="aoj_does_not_exist",
                        messages=["There needs to be an area of jurisdiction"],
                    )
                ]
            )

        result: dict = {
            "id": aoj.id,
            "title": aoj.title,
            "administrative_borders_id": aoj.administrative_borders_id,
            "administrative_borders_domain": aoj.administrative_borders_domain,
            "administrative_borders_date": aoj.administrative_borders_date,
            "created_date": aoj.created_date,
        }
        return result

    async def _get_bill_attachments(
        self, session: AsyncSession, publication_version: PublicationVersionTable, bill_frbr: BillFrbr
    ) -> list[dict]:
        result: list[dict] = []

        attachments: list[
            PublicationVersionAttachmentTable
        ] = await self._version_attachment_repository.get_by_version_id_with_binary(session, publication_version.id)
        for attachment in attachments:
            work_other = f"pdf-{bill_frbr.work_other}-{attachment.id}"

            frbr = dso_models.PubdataFRBR(
                work_province_id=bill_frbr.work_province_id,
                work_date=bill_frbr.work_date,
                work_other=work_other,
                expression_language=bill_frbr.expression_language,
                expression_date=bill_frbr.expression_date,
                expression_version=1,
            )
            attachment_dict: dict = {
                "id": attachment.id,
                "uuid": attachment.file.id,
                "filename": attachment.filename,
                "title": attachment.title,
                "binary": attachment.file.binary,
                "frbr": frbr,
            }
            result.append(attachment_dict)

        return result
