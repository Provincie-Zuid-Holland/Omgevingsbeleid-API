import uuid

from app.api.domains.werkingsgebieden.repositories.area_geometry_repository import AreaGeometryRepository


class PostgresqlAreaGeometryRepository(AreaGeometryRepository):
    def _text_to_geometry(self, key: str) -> str:
        return f"ST_GeomFromText(:{key}, 28992)"

    def _geometry_to_text(self, column: str) -> str:
        return f"ST_AsText({column})"

    def _format_uuid(self, idx: uuid.UUID) -> str:
        return str(idx)

    def _calculate_hex(self, column: str) -> str:
        return f"encode(ST_AsEWKB({column}), 'hex')"
