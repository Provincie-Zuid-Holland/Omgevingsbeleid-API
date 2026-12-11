import uuid

from app.api.domains.werkingsgebieden.repositories.geometry_repository import GeometryRepository


class SqliteGeometryRepository(GeometryRepository):
    def _text_to_geometry(self, key: str) -> str:
        return f"GeomFromText(:{key}, 28992)"

    def _geometry_to_text(self, column: str) -> str:
        return f"AsText({column})"

    def _format_uuid(self, idx: uuid.UUID) -> str:
        return idx.hex

    def _calculate_hex(self, column: str) -> str:
        return f"hex({column})"
