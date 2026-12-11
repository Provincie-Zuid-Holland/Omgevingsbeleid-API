import uuid

from app.api.domains.werkingsgebieden.repositories.input_geo.input_geo_onderverdeling_repository import (
    InputGeoOnderverdelingRepository,
)


class PostgresqlInputGeoOnderverdelingRepository(InputGeoOnderverdelingRepository):
    def _text_to_geometry(self, key: str) -> str:
        return f"ST_GeomFromText(:{key}, 28992)"

    def _format_uuid(self, idx: uuid.UUID) -> str:
        return str(idx)
