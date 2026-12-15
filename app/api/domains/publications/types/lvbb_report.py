from datetime import datetime

from pydantic import BaseModel, Field


class Uitspraak(BaseModel):
    property: str
    value: str | None = None


class Melding(BaseModel):
    code: str
    ernst: str
    soort: str | None = None
    categorie: str | None = None
    beschrijving: str | None = None
    metadata: list[Uitspraak] = Field(default_factory=list)


class Verslag(BaseModel):
    id_levering: str
    tijdstip_verslag: datetime | None = None
    voortgang: str | None = None
    uitkomst: str | None = None
    meldingen: list[Melding] = Field(default_factory=list)

    def has_code(self, code: str) -> bool:
        return any(melding.code == code for melding in self.meldingen)


class LvbbReport(BaseModel):
    uitkomst: str
    verslag: Verslag
