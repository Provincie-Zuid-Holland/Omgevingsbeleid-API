from datetime import datetime

from lxml import etree
from pydantic import BaseModel, Field

LVBB_REPORT_NAMESPACES: dict[str, str] = {
    "lvbb": "http://www.overheid.nl/2017/lvbb",
    "stop": "http://www.overheid.nl/2017/stop",
}


def _text_from_xpath(element: etree._Element, path: str) -> str | None:
    value: str = element.xpath(f"normalize-space({path})", namespaces=LVBB_REPORT_NAMESPACES)
    return value or None


def _required_text_from_xpath(element: etree._Element, path: str) -> str:
    value: str | None = _text_from_xpath(element, path)
    if value is None:
        raise ValueError(f"Missing required element: {path}")
    return value


class Uitspraak(BaseModel):
    property: str
    value: str | None = None

    @classmethod
    def from_element(cls, element: etree._Element) -> "Uitspraak":
        return cls(
            property=element.get("property", ""),
            value=_text_from_xpath(element, "."),
        )


class Melding(BaseModel):
    code: str
    ernst: str
    soort: str | None = None
    categorie: str | None = None
    beschrijving: str | None = None
    metadata: list[Uitspraak] = Field(default_factory=list)

    @classmethod
    def from_element(cls, element: etree._Element) -> "Melding":
        return cls(
            code=_required_text_from_xpath(element, "stop:code"),
            ernst=_required_text_from_xpath(element, "stop:ernst"),
            soort=_text_from_xpath(element, "stop:soort"),
            categorie=_text_from_xpath(element, "stop:categorie"),
            beschrijving=_text_from_xpath(element, "stop:beschrijving"),
            metadata=[
                Uitspraak.from_element(e)
                for e in element.xpath("stop:metadata/stop:uitspraak", namespaces=LVBB_REPORT_NAMESPACES)
            ],
        )

    def get_uitspraak(self, name: str) -> str | None:
        return next((u.value for u in self.metadata if u.property == name), None)

    @property
    def metadata_dict(self) -> dict[str, str | None]:
        return {u.property: u.value for u in self.metadata}


class Verslag(BaseModel):
    id_levering: str
    tijdstip_verslag: datetime | None = None
    voortgang: str | None = None
    uitkomst: str | None = None
    meldingen: list[Melding] = Field(default_factory=list)

    @classmethod
    def from_element(cls, element: etree._Element) -> "Verslag":
        return cls(
            id_levering=_required_text_from_xpath(element, "lvbb:idLevering"),
            tijdstip_verslag=_text_from_xpath(element, "lvbb:tijdstipVerslag"),
            voortgang=_text_from_xpath(element, "lvbb:voortgang"),
            uitkomst=_text_from_xpath(element, "lvbb:uitkomst"),
            meldingen=[
                Melding.from_element(e)
                for e in element.xpath("lvbb:meldingen/lvbb:melding", namespaces=LVBB_REPORT_NAMESPACES)
            ],
        )

    def find_meldingen(self, code: str) -> list[Melding]:
        return [m for m in self.meldingen if m.code == code]

    def has_code(self, code: str) -> bool:
        return any(m.code == code for m in self.meldingen)


class LvbbReport(BaseModel):
    uitkomst: str
    verslag: Verslag

    @classmethod
    def from_xml(cls, content: bytes | str) -> "LvbbReport":
        if isinstance(content, str):
            content = content.encode("utf-8")
        root: etree._Element = etree.fromstring(content, etree.XMLParser(resolve_entities=False, no_network=True))

        verslag: list[etree._Element] = root.xpath("lvbb:verslag", namespaces=LVBB_REPORT_NAMESPACES)
        if not verslag:
            raise ValueError("Missing required element: lvbb:verslag")

        return cls(
            uitkomst=_required_text_from_xpath(root, "lvbb:uitkomst"),
            verslag=Verslag.from_element(verslag[0]),
        )
