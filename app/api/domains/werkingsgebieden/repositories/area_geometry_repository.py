import uuid
from abc import ABCMeta, abstractmethod
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.domains.werkingsgebieden.repositories.area_repository import AreaRepository
from app.core.tables.others import AreasTable
from app.core.tables.werkingsgebieden import InputGeoOnderverdelingenTable


# @todo: can we simplify this whole file now?
class AreaGeometryRepository(AreaRepository, metaclass=ABCMeta):
    @abstractmethod
    def _text_to_geometry(self, key: str) -> str:
        pass

    @abstractmethod
    def _geometry_to_text(self, column: str) -> str:
        pass

    @abstractmethod
    def _format_uuid(self, idx: uuid.UUID) -> str:
        pass

    @abstractmethod
    def _calculate_hex(self, column: str) -> str:
        pass

    async def get_geometry_hash(self, session: AsyncSession, idx: uuid.UUID) -> str | None:
        # TODO to SQLAlchemy
        params = {
            "id": self._format_uuid(idx),
        }
        sql = f"""
            SELECT
                {self._calculate_hex("geometry")}
            FROM
                areas
            WHERE
                id = :id
            """

        row = (await session.execute(text(sql), params)).fetchone()
        if row is None:
            return None
        return row[0]

    async def create_area(
        self,
        session: AsyncSession,
        idx: uuid.UUID,
        created_date: datetime,
        created_by_id: uuid.UUID,
        onderverdeling: InputGeoOnderverdelingenTable,
    ):
        gml: str = await session.scalar(
            select(InputGeoOnderverdelingenTable.gml).where(InputGeoOnderverdelingenTable.id == onderverdeling.id)
        )
        area = AreasTable(
            id=idx,
            created_date=created_date,
            created_by_id=created_by_id,
            geometry=None,
            gml=gml,
            source_uuid=onderverdeling.id,
            source_title=onderverdeling.title,
            source_symbol=onderverdeling.symbol,
            source_created_date=onderverdeling.created_date,
            source_geometry_index=onderverdeling.geometry_hash[0:10],
            source_geometry_hash=onderverdeling.geometry_hash,
        )
        session.add(area)
        await session.flush()

        put_geometry_params = {
            "input_id": self._format_uuid(onderverdeling.id),
            "area_id": self._format_uuid(idx),
        }
        # TODO to SQLAlchemy
        # @todo: fix this
        put_geometry_stmt = """
            UPDATE
                areas
            SET
                geometry = (
                    SELECT
                        geometry
                    FROM
                        input_geo_onderverdeling
                    WHERE
                        id = :input_id
                )
            WHERE
                id = :area_id
        """
        await session.execute(text(put_geometry_stmt), put_geometry_params)

    async def get_area(self, session: AsyncSession, idx: uuid.UUID) -> dict:
        row = await self.get_area_optional(session, idx)
        if row is None:
            raise RuntimeError(f"Area with id {idx} does not exist")
        return row

    async def get_area_optional(self, session: AsyncSession, idx: uuid.UUID) -> dict | None:
        # TODO to SQLAlchemy
        params = {
            "id": self._format_uuid(idx),
        }
        sql = f"""
            SELECT
                id, created_date, created_by,
                {self._geometry_to_text("geometry")} AS geometry,
                source_title, source_symbol
            FROM
                areas
            WHERE
                id = :id
            """
        row = (await session.execute(text(sql), params)).fetchone()
        if row is None:
            return None

        row_dict = row._asdict()
        return row_dict

    # TODO: WIP - not used yet. combine query for multiple areas for performance
    async def get_areas(self, session: AsyncSession, ids: list[uuid.UUID]) -> dict[uuid.UUID, dict]:
        placeholders = ", ".join(f":uuid{i}" for i in range(len(ids)))
        params = {f"id{i}": idx for i, idx in enumerate(ids)}
        # TODO to SQLAlchemy
        sql = f"""
            SELECT
                id, created_date, created_by,
                {self._geometry_to_text("geometry")} AS geometry,
                source_title, source_symbol
            FROM
                areas
            WHERE
                id IN ({placeholders})
            """
        rows = (await session.execute(text(sql), params)).fetchall()
        return {row.UUID: row._asdict() for row in rows}
