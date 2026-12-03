import uuid
from collections.abc import Sequence
from datetime import date

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, selectinload
from sqlalchemy.sql import func

from app.api.base_repository import BaseRepository
from app.api.utils.pagination import PaginatedQueryResult, SortedPagination
from app.core.tables.werkingsgebieden import InputGeoWerkingsgebiedenTable


class InputGeoWerkingsgebiedenRepository(BaseRepository):
    async def get_by_id(
        self, session: AsyncSession, werkingsgbied_uuid: uuid.UUID
    ) -> InputGeoWerkingsgebiedenTable | None:
        stmt = (
            select(InputGeoWerkingsgebiedenTable)
            .where(InputGeoWerkingsgebiedenTable.id == werkingsgbied_uuid)
            .options(selectinload(InputGeoWerkingsgebiedenTable.onderverdelingen))
        )
        return await self.fetch_first(session, stmt)

    async def get_by_title_paginated(
        self, session: AsyncSession, title: str, from_date: date | None
    ) -> Sequence[InputGeoWerkingsgebiedenTable]:
        stmt = select(InputGeoWerkingsgebiedenTable).filter(InputGeoWerkingsgebiedenTable.title == title)
        if from_date:
            stmt = stmt.filter(InputGeoWerkingsgebiedenTable.created_date >= from_date)

        result: Sequence[InputGeoWerkingsgebiedenTable] = (await session.scalars(stmt)).all()
        return result

    async def get_unique_paginated(self, session: AsyncSession, pagination: SortedPagination) -> PaginatedQueryResult:
        row_number = (
            func.row_number()
            .over(
                partition_by=InputGeoWerkingsgebiedenTable.title,
                order_by=desc(InputGeoWerkingsgebiedenTable.created_date),
            )
            .label("_row_number")
        )

        subq = select(
            InputGeoWerkingsgebiedenTable,
            row_number,
        ).subquery("subq")

        aliased_objects = aliased(InputGeoWerkingsgebiedenTable, subq)
        stmt = select(aliased_objects).filter(subq.c._row_number == 1)
        sort_column = getattr(subq.c, pagination.sort.column)

        return await self.fetch_paginated(
            session=session,
            statement=stmt,
            offset=pagination.offset,
            limit=pagination.limit,
            sort=(sort_column, pagination.sort.order),
        )
