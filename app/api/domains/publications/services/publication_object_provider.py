from sqlalchemy.ext.asyncio import AsyncSession

from app.api.domains.publications.repositories.publication_object_repository import (
    PUBLICATION_BASE_FIELDS,
    PublicationObjectRepository,
)
from app.core.services.object_field_mapping_provider import ObjectFieldMappingProvider
from app.core.tables.publications import ObjectFieldMapTypeAdapter, PublicationTemplateTable, PublicationVersionTable


class PublicationObjectProvider:
    def __init__(
        self,
        publication_object_repository: PublicationObjectRepository,
        object_field_mapping_provider: ObjectFieldMappingProvider,
    ):
        self._publication_object_repository: PublicationObjectRepository = publication_object_repository
        self._object_field_mapping_provider: ObjectFieldMappingProvider = object_field_mapping_provider

    async def get_objects(
        self,
        session: AsyncSession,
        publication_version: PublicationVersionTable,
    ) -> list[dict]:
        template: PublicationTemplateTable = publication_version.publication.template
        object_field_map: dict[str, list[str]] = template.object_field_map or {}
        requested_fields: set[str] = {field for field_list in object_field_map.values() for field in field_list}
        objects: list[dict] = await self._publication_object_repository.fetch_objects(
            session,
            publication_version.publication.module_id,
            publication_version.module_status.created_date,
            template.object_types,
            list(requested_fields),
        )

        objects = self._filter_object_fields(object_field_map, objects)

        return objects

    def _filter_object_fields(self, object_field_map: dict[str, list[str]], objects: list[dict]) -> list[dict]:
        ObjectFieldMapTypeAdapter.validate_python(object_field_map)

        result: list[dict] = []
        for obj in objects:
            obj_type: str = obj["object_type"]
            type_specific_fields: set[str] = set(object_field_map.get(obj_type, []))
            allowed_fields: set[str] = PUBLICATION_BASE_FIELDS | {"module_id"} | type_specific_fields

            # @NOTE: I'm not sure anymore why we keep fields with underscores here
            cleaned: dict = {
                key: value
                for key, value in obj.items()
                if key in allowed_fields or (isinstance(key, str) and key.startswith("_"))
            }

            result.append(cleaned)

        return result
