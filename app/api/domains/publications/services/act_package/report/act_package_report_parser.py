from lxml import etree

from app.api.domains.publications.types.lvbb_report import LvbbReport, Melding, Uitspraak, Verslag

LVBB_REPORT_NAMESPACES: dict[str, str] = {
    "lvbb": "http://www.overheid.nl/2017/lvbb",
    "stop": "http://www.overheid.nl/2017/stop",
}


class ActPackageReportParser:
    def _text_from_xpath(self, element: etree._Element, path: str) -> str | None:
        value: str = element.xpath(f"normalize-space({path})", namespaces=LVBB_REPORT_NAMESPACES)
        return value or None

    def _required_text_from_xpath(self, element: etree._Element, path: str) -> str:
        value: str | None = self._text_from_xpath(element, path)
        if value is None:
            raise ValueError(f"Missing required element: {path}")
        return value

    def parse(self, xml_content: str) -> LvbbReport:
        if isinstance(xml_content, str):
            xml_content = xml_content.encode("utf-8")
        root: etree._Element = etree.fromstring(xml_content, etree.XMLParser(resolve_entities=False, no_network=True))

        verslag: list[etree._Element] = root.xpath("lvbb:verslag", namespaces=LVBB_REPORT_NAMESPACES)
        if not verslag:
            raise ValueError("Missing required element: lvbb:verslag")

        return LvbbReport(
            uitkomst=self._required_text_from_xpath(root, "lvbb:uitkomst"),
            verslag=self.get_verslag_from_element(verslag[0]),
        )

    def get_verslag_from_element(self, element: etree._Element) -> Verslag:
        return Verslag(
            id_levering=self._required_text_from_xpath(element, "lvbb:idLevering"),
            tijdstip_verslag=self._text_from_xpath(element, "lvbb:tijdstipVerslag"),
            voortgang=self._text_from_xpath(element, "lvbb:voortgang"),
            uitkomst=self._text_from_xpath(element, "lvbb:uitkomst"),
            meldingen=[
                self.get_melding_from_element(melding_element)
                for melding_element in element.xpath("lvbb:meldingen/lvbb:melding", namespaces=LVBB_REPORT_NAMESPACES)
            ],
        )

    def get_melding_from_element(self, element: etree._Element) -> Melding:
        return Melding(
            code=self._required_text_from_xpath(element, "stop:code"),
            ernst=self._required_text_from_xpath(element, "stop:ernst"),
            soort=self._text_from_xpath(element, "stop:soort"),
            categorie=self._text_from_xpath(element, "stop:categorie"),
            beschrijving=self._text_from_xpath(element, "stop:beschrijving"),
            metadata=[
                self.get_uitspraak_from_element(uitspraak_element)
                for uitspraak_element in element.xpath(
                    "stop:metadata/stop:uitspraak", namespaces=LVBB_REPORT_NAMESPACES
                )
            ],
        )

    def get_uitspraak_from_element(self, element: etree._Element) -> Uitspraak:
        return Uitspraak(
            property=element.get("property", ""),
            value=self._text_from_xpath(element, "."),
        )
