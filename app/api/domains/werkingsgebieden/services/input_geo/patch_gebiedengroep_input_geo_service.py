import uuid
from datetime import UTC, datetime
from enum import Enum

from fastapi import HTTPException, status
from slugify import slugify
from sqlalchemy import String, func, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

import app.api.domains.modules.services.manage_object_context_service as mocs
from app.api.domains.modules.repositories.module_object_repository import ModuleObjectRepository
from app.api.domains.modules.services.manage_object_context_service import ManageObjectContextService
from app.api.domains.objects.repositories.object_static_repository import ObjectStaticRepository
from app.api.domains.werkingsgebieden.repositories.area_geometry_repository import AreaGeometryRepository
from app.api.domains.werkingsgebieden.repositories.area_repository import AreaRepository
from app.core.tables.modules import ModuleObjectContextTable, ModuleObjectsTable
from app.core.tables.objects import ObjectStaticsTable
from app.core.tables.others import AreasTable
from app.core.tables.users import UsersTable
from app.core.tables.werkingsgebieden import InputGeoOnderverdelingenTable, InputGeoWerkingsgebiedenTable


class ObjectResultType(str, Enum):
    CREATED = "CREATED"
    UPDATED = "UPDATED"
    IGNORED = "IGNORED"


class PatchGebiedengroepInputGeoService:
    def __init__(
        self,
        object_static_repository: ObjectStaticRepository,
        module_object_repository: ModuleObjectRepository,
        object_context_service: ManageObjectContextService,
        area_repository: AreaRepository,
        area_geometry_repository: AreaGeometryRepository,
        session: AsyncSession,
        user: UsersTable,
        onderverdeling_object_type: str,
        input_geo_werkingsgebied: InputGeoWerkingsgebiedenTable,
    ):
        self._object_static_repository: ObjectStaticRepository = object_static_repository
        self._module_object_repository: ModuleObjectRepository = module_object_repository
        self._object_context_service: ManageObjectContextService = object_context_service
        self._area_repository: AreaRepository = area_repository
        self._area_geometry_repository: AreaGeometryRepository = area_geometry_repository
        self._session: AsyncSession = session
        self._user: UsersTable = user
        self._onderverdeling_object_type: str = onderverdeling_object_type
        self._input_geo_werkingsgebied: InputGeoWerkingsgebiedenTable = input_geo_werkingsgebied
        self._timepoint: datetime = datetime.now(UTC)

    async def patch(self, main_obj: ModuleObjectsTable) -> ModuleObjectsTable:
        used_sub_codes: set[str] = set()
        something_changed: bool = False

        for onderverdeling in self._input_geo_werkingsgebied.onderverdelingen:
            sub_object_static: ObjectStaticsTable = await self._ensure_static_object(
                main_obj,
                onderverdeling,
            )
            area_id: uuid.UUID = await self._ensure_area(onderverdeling)
            _sub_object_context: ModuleObjectContextTable = await self._ensure_object_context(
                sub_object_static,
                main_obj.module_id,
            )

            object_result_action, _sub_object = await self._ensure_object_newest_area(
                sub_object_static,
                main_obj.module_id,
                area_id,
                onderverdeling.title,
            )
            if object_result_action in [ObjectResultType.CREATED, ObjectResultType.UPDATED]:
                something_changed = True

            used_sub_codes.add(sub_object_static.code)

        if main_obj.source_title != self._input_geo_werkingsgebied.title:
            something_changed = True
        if main_obj.source_uuid != self._input_geo_werkingsgebied.id:
            something_changed = True

        # Patch the main object and set the "gebieden"
        if something_changed:
            new_main_obj: ModuleObjectsTable = await self._module_object_repository.patch_module_object(
                self._session,
                main_obj,
                {
                    "gebieden": list(used_sub_codes),
                    "source_title": self._input_geo_werkingsgebied.title,
                    "source_uuid": self._input_geo_werkingsgebied.id,
                },
                self._timepoint,
                self._user.id,
            )
            self._session.add(new_main_obj)
            await self._session.flush()
            await self._session.commit()

            return new_main_obj

        return main_obj

    async def _ensure_static_object(
        self,
        main_obj: ModuleObjectsTable,
        onderverdeling: InputGeoOnderverdelingenTable,
    ) -> ObjectStaticsTable:
        source_key: str = slugify(f"igo:{onderverdeling.title}")
        sub_obj_static: ObjectStaticsTable | None = await self._object_static_repository.get_by_source(
            self._session,
            source_key,
        )
        if sub_obj_static:
            return sub_obj_static

        return await self._create_object_static(main_obj, onderverdeling, source_key)

    async def _create_object_static(
        self,
        main_obj: ModuleObjectsTable,
        onderverdeling: InputGeoOnderverdelingenTable,
        source_key: str,
    ) -> ObjectStaticsTable:
        generate_id_subq = (
            select(func.coalesce(func.max(ObjectStaticsTable.object_id), 0) + 1)
            .select_from(ObjectStaticsTable)
            .filter(ObjectStaticsTable.object_type == self._onderverdeling_object_type)
            .scalar_subquery()
        )

        stmt = (
            insert(ObjectStaticsTable)
            .values(
                object_type=self._onderverdeling_object_type,
                object_id=generate_id_subq,
                code=(self._onderverdeling_object_type + "-" + func.cast(generate_id_subq, String)),
                cached_title=onderverdeling.title,
                source_identifier=source_key,
                # These are inherited from the parent object
                owner_1_id=main_obj.object_statics.owner_1_id,
                owner_2_id=main_obj.object_statics.owner_2_id,
                owner_3_id=main_obj.object_statics.owner_3_id,
                client_1_id=main_obj.object_statics.client_1_id,
            )
            .returning(ObjectStaticsTable)
        )

        response: ObjectStaticsTable | None = (await self._session.execute(stmt)).scalars().first()
        if response is None:
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Failed to create new object static")

        return response

    async def _ensure_area(self, onderverdeling: InputGeoOnderverdelingenTable) -> uuid.UUID:
        if not onderverdeling.geometry_hash:
            raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Onderverdeling does not have an Hash")

        # These sources hashes are not unique sadly
        # We try to push for the most correct area by filtering by title first
        existing_area: AreasTable | None = await self._area_repository.get_by_source_hash_and_title(
            self._session,
            onderverdeling.geometry_hash,
            onderverdeling.title,
        )
        if existing_area:
            return existing_area.id

        area_id: uuid.UUID = uuid.uuid4()
        await self._area_geometry_repository.create_area(
            self._session,
            area_id,
            self._timepoint,
            self._user.id,
            onderverdeling,
        )
        return area_id

    async def _ensure_object_context(
        self, sub_object_static: ObjectStaticsTable, module_id: int
    ) -> ModuleObjectContextTable:
        request = mocs.ExistRequest(
            module_id=module_id,
            object_type=sub_object_static.object_type,
            object_id=sub_object_static.object_id,
            timepoint=self._timepoint,
            original_adjust_on=None,
            explanation="",
            conclusion="",
            user_uuid=self._user.id,
        )
        result: mocs.Result = await self._object_context_service.ensure_exists(
            self._session,
            request,
        )
        return result.object_context

    async def _ensure_object_newest_area(
        self,
        sub_object_static: ObjectStaticsTable,
        module_id: int,
        area_id: uuid.UUID,
        title: str,
    ) -> tuple[ObjectResultType, ModuleObjectsTable]:
        existing_object: (
            ModuleObjectsTable | None
        ) = await self._module_object_repository.get_latest_by_module_id_object_code(
            self._session,
            module_id,
            sub_object_static.code,
        )
        if existing_object is None:
            return ObjectResultType.CREATED, self._create_sub_object(sub_object_static, module_id, area_id, title)

        if existing_object.area_id != area_id or existing_object.deleted:
            return ObjectResultType.UPDATED, await self._modify_sub_object(existing_object, area_id, title)

        return ObjectResultType.IGNORED, existing_object

    def _create_sub_object(
        self,
        sub_object_static: ObjectStaticsTable,
        module_id: int,
        area_id: uuid.UUID,
        title: str,
    ) -> ModuleObjectsTable:
        module_object = ModuleObjectsTable()

        module_object.module_id = module_id
        module_object.object_type = sub_object_static.object_type
        module_object.object_id = sub_object_static.object_id
        module_object.code = sub_object_static.code
        module_object.area_id = area_id
        module_object.title = title
        module_object.adjust_on = None
        module_object.id = uuid.uuid4()
        module_object.created_date = self._timepoint
        module_object.created_by_id = self._user.id
        module_object.modified_date = self._timepoint
        module_object.modified_by_id = self._user.id

        self._session.add(module_object)
        return module_object

    async def _modify_sub_object(
        self, existing_object: ModuleObjectsTable, area_id: uuid.UUID, title: str
    ) -> ModuleObjectsTable:
        patched_sub_object: ModuleObjectsTable = await self._module_object_repository.patch_module_object(
            self._session,
            existing_object,
            {
                "area_id": area_id,
                "title": title,
                "deleted": False,
            },
            self._timepoint,
            self._user.id,
        )
        self._session.add(patched_sub_object)
        return patched_sub_object


class PatchGebiedengroepInputGeoServiceFactory:
    def __init__(
        self,
        object_static_repository: ObjectStaticRepository,
        module_object_repository: ModuleObjectRepository,
        object_context_service: ManageObjectContextService,
        area_repository: AreaRepository,
        area_geometry_repository: AreaGeometryRepository,
    ):
        self._object_static_repository: ObjectStaticRepository = object_static_repository
        self._module_object_repository: ModuleObjectRepository = module_object_repository
        self._object_context_service: ManageObjectContextService = object_context_service
        self._area_repository: AreaRepository = area_repository
        self._area_geometry_repository: AreaGeometryRepository = area_geometry_repository

    def create_service(
        self,
        session: AsyncSession,
        user: UsersTable,
        onderverdeling_object_type: str,
        input_geo_werkingsgebied: InputGeoWerkingsgebiedenTable,
    ) -> PatchGebiedengroepInputGeoService:
        return PatchGebiedengroepInputGeoService(
            self._object_static_repository,
            self._module_object_repository,
            self._object_context_service,
            self._area_repository,
            self._area_geometry_repository,
            session,
            user,
            onderverdeling_object_type,
            input_geo_werkingsgebied,
        )
