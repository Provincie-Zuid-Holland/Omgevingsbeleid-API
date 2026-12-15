import uuid
from collections.abc import Callable, Iterable, Sequence

from sqlalchemy import ColumnElement, Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.base_repository import BaseRepository
from app.api.domains.modules import ModuleObjectRepository
from app.api.domains.objects.repositories import ObjectRepository
from app.api.domains.others.repositories import StorageFileRepository
from app.api.domains.publications.repositories import PublicationStorageFileRepository
from app.core.tables.modules import ModuleObjectsTable
from app.core.tables.objects import ObjectsTable
from app.core.tables.others import AssetsTable, StorageFileTable
from app.core.tables.publications import PublicationStorageFileTable

type ObjectTableType = ObjectsTable | ModuleObjectsTable
type StorageFileTableType = StorageFileTable | PublicationStorageFileTable
type StorageFileRepositoryType = StorageFileRepository | PublicationStorageFileRepository
type SubjectTableType = StorageFileTableType | AssetsTable
type Report = dict[SubjectTableType, list[str]]
type FilterStrategy = Callable[[type[ObjectTableType]], ColumnElement[bool]]
type KeyStrategy = Callable[[ObjectTableType], Iterable[uuid.UUID]]


class ObjectLookups:
    def __init__(
        self,
        session: AsyncSession,
        object_repository: ObjectRepository,
        module_object_repository: ModuleObjectRepository,
    ):
        self._session: AsyncSession = session
        self._object_repository: ObjectRepository = object_repository
        self._module_object_repository: ModuleObjectRepository = module_object_repository

    async def create_all(
        self,
        filter_strategy: FilterStrategy,
        key_strategy: KeyStrategy,
    ):
        self._objects_lookup: dict[uuid.UUID, list[ObjectTableType]] = await self._create_lookup(
            ObjectsTable, self._object_repository, filter_strategy, key_strategy
        )
        self._module_objects_lookup: dict[uuid.UUID, list[ObjectTableType]] = await self._create_lookup(
            ModuleObjectsTable, self._module_object_repository, filter_strategy, key_strategy
        )

    async def _create_lookup(
        self,
        table_type: type[ObjectsTable | ModuleObjectsTable],
        repository: BaseRepository,
        filter_strategy: FilterStrategy,
        key_strategy: KeyStrategy,
    ) -> dict[uuid.UUID, list[ObjectTableType]]:
        stmt: Select = select(table_type).filter(filter_strategy(table_type))
        objects_with_files: Sequence[ObjectTableType] = await repository.fetch_all(self._session, stmt)
        lookup: dict[uuid.UUID, list[ObjectTableType]] = {}
        for object_current in objects_with_files:
            for key in key_strategy(object_current):
                lookup.setdefault(key, []).append(object_current)
        return lookup

    def get_log(self, subject_uuid: uuid.UUID) -> str | None:
        objects: list[ObjectTableType] = self._objects_lookup.get(subject_uuid, [])
        module_objects: list[ObjectTableType] = self._module_objects_lookup.get(subject_uuid, [])
        parts = [f"valid object {o.code}" for o in objects] + [
            f"module object {mo.code} from module {mo.module_id}" for mo in module_objects
        ]
        return (" used in " + ", ".join(parts)) if parts else None
