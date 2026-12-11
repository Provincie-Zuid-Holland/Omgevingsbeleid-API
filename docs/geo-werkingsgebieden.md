# Geo en werkingsgebieden

Beleid kan gelden voor een bepaald gebied. De vormen van die gebieden komen van buiten de API. Redacteuren koppelen
ze binnen een module aan beleid, en bij publicatie worden ze geo-informatieobjecten (GIO's) in het pakket voor de
landelijke voorziening.

De API bewaart de vormen, maar heeft geen endpoint dat ze teruggeeft als GeoJSON, WKT of GML.

## Waar de gebieden vandaan komen

De brongegevens staan in drie tabellen. Een apart geo-proces vult ze, en de API leest ze alleen.

| Tabel | Wat erin staat |
|---|---|
| `input_geo_werkingsgebieden` | Een werkingsgebied met titel, omschrijving en aanmaakdatum. Een nieuwe versie is een nieuwe rij met dezelfde titel |
| `input_geo_onderverdeling` | Eén vorm per rij: de geometrie, dezelfde vorm als GML, een symbool en een `geometry_hash` |
| `input_geo_werkingsgebieden_onderverdelingen` | Welke onderverdelingen bij welk werkingsgebied horen. Een werkingsgebied heeft er één of meer |

Het geo-proces moet zich aan een paar afspraken houden.

- De coördinaten zijn in RD (EPSG:28992), met GML 3.2 waarin `srsName="urn:ogc:def:crs:EPSG::28992"` staat.
- Iedere vorm heeft een `geometry_hash` van 64 tekens die verandert zodra de vorm verandert. De API herkent een
  gewijzigde vorm alleen aan die hash.
- Iedere nieuwe versie van een werkingsgebied is een nieuwe rij in `input_geo_werkingsgebieden`, met dezelfde titel
  als de vorige versie. De onderverdelingen zijn ook nieuw, maar de titel van iedere vorm blijft gelijk.

Met deze endpoints kies je een werkingsgebied.

| Endpoint | Wat het teruggeeft |
|---|---|
| `GET /input-geo/werkingsgebieden/latest` | Per titel alleen de nieuwste versie, gepagineerd met `offset` en `limit` (maximaal 1000) en te sorteren met `sort_column=title` of `sort_column=created_date` |
| `GET /input-geo/werkingsgebieden/history?title=Water&from_date=2025-02-01` | Alle versies van het werkingsgebied met die titel, eventueel vanaf een datum |
| `GET /input-geo/werkingsgebieden/detail/{uuid}` | Eén versie met de lijst van onderverdelingen (id, titel en `geometry_hash`, zonder vorm) |

## Gebieden koppelen aan beleid

Daarvoor zijn drie objecttypen.

| Objecttype | Wat het is |
|---|---|
| `gebied` | Eén vorm. Het object verwijst met `area_id` naar een eigen kopie van een onderverdeling. Die kopie verandert niet meer, ook niet als de bron een nieuwe versie krijgt |
| `gebiedengroep` | Een groep gebieden uit één werkingsgebied, bijvoorbeeld `gebieden: ["gebied-12", "gebied-13"]`. `source_title` en `source_uuid` zeggen uit welk werkingsgebied de groep komt |
| `gebiedsaanwijzing` | Een gebiedsaanwijzing volgens de DSO-waardelijsten, zoals `ref_type: "natuur"`, met in `target_codes` de gebieden of gebiedengroepen waarvoor ze geldt |

Een redacteur koppelt een werkingsgebied zo aan beleid:

1. Voeg in de module een `gebiedengroep` toe, of neem een bestaande op in de module.
2. Kies het werkingsgebied voor de groep:

   ```http
   PATCH /modules/5/object/gebiedengroep/510/use/0544fbae-bf6f-48ce-bcc4-9159f9eb1bf2
   ```
   (vanaf nu noemen we deze endpoint `/use/`)

   Dit verzoek heeft geen body. De API maakt in dezelfde module voor iedere onderverdeling een `gebied`-object aan,
   of werkt het bestaande bij, en zet de codes van die gebieden in `gebieden` van de groep. Het antwoord bevat de id
   van de nieuwe versie van de groep, zoals `{"UUID": "3f1c…"}`.
3. Verwijs vanuit een beleidskeuze of maatregel naar de groep met `gebiedengroep_code: "gebiedengroep-510"`.

Een onderverdeling hoort altijd bij hetzelfde `gebied`, ook in andere modules, zolang de titel gelijk blijft. Valt
een onderverdeling weg uit het werkingsgebied, dan haalt de API het gebied alleen uit de lijst `gebieden`. Het
gebied zelf wordt niet beëindigd.

De velden `gebieden` en `source_uuid` van een gebiedengroep en het veld `area_id` van een gebied kun je niet met
een gewone PATCH wijzigen. Dat gaat alleen via `/use/`. 

### Gebiedsaanwijzingen

Een gebiedsaanwijzing maak je aan met labels uit de DSO-waardelijst, die je opvraagt met
`GET /publication-dso-value-lists/area-designation`:

```json
{
  "title": "Bebouwingscontour houtkap",
  "ref_type": "natuur",
  "ref_group": "bebouwingscontour houtkap",
  "target_codes": ["gebiedengroep-510", "gebied-3"]
}
```

`ref_type` is het label van het aanwijzingstype en `ref_group` het label van een waarde binnen dat type. In
`target_codes` kan je alleen codes van gebieden en gebiedengroepen die nu gelden of in dezelfde module zitten.

In de tekst van beleidsobjecten kan je dan verwijzen naar een gebiedsaanwijzing met een link:

```html
<a data-hint-type="gebiedsaanwijzing" data-code="gebiedsaanwijzing-2">houtkap binnen de contour</a>
```

Hoe beleidsobjecten de gekoppelde groep en de aangewezen gebieden in hun response meekrijgen, stel je in met de
services `join_gebiedengroepen` en `join_gebiedsaanwijzingen`, zoals beschreven in
[Config: objecten](config-objecten.md#services).

## Een nieuwe versie van een werkingsgebied

Levert het geo-proces een nieuwe versie aan, dan blijven bestaande gebieden de oude kopie gebruiken. Roep `/use/`
opnieuw aan met de id van de nieuwe versie om over te stappen.

## Controles in de module

`GET /modules/{module_id}/validate` controleert onder meer de gebieden. De module kan pas de status Vastgesteld
krijgen als er geen fouten meer zijn. Waarschuwingen houden dat niet tegen.

| Situatie | Melding |
|---|---|
| Een gebied heeft geen `area_id`, of de kopie bestaat niet meer | Fout |
| De onderverdeling van een gebied komt in de bron niet meer voor | Waarschuwing |
| De bron heeft een nieuwere vorm voor dezelfde onderverdeling | Waarschuwing. Roep `/use/` opnieuw aan om de nieuwe vorm te gebruiken |
| `ref_type` of `ref_group` van een gebiedsaanwijzing staat niet in de waardelijst, of het type is vervallen | Fout |
| De waarde van een gebiedsaanwijzing is vervallen | Waarschuwing |
| Een link naar een gebiedsaanwijzing in een tekst heeft geen tekst | Waarschuwing |
| Een gebiedengroep zonder gebieden, of met codes die niet bestaan | Fout |

## Bij publicatie

Een gebiedengroep wordt een GIO als een beleidsobject in de publicatie ernaar verwijst met `gebiedengroep_code`.
Iedere gebiedsaanwijzing waarnaar een tekst linkt, wordt ook een GIO.

Voor een publicatie met gebieden moet het volgende geregeld zijn:

- **Velden in het template.** `object_field_map` in het template moet deze velden bevatten:
  `gebied: [title, area_id]`, `gebiedengroep: [title, gebieden]` en
  `gebiedsaanwijzing: [title, target_codes, ref_type, ref_group]`. Voeg bij de beleidsobjecten
  `gebiedengroep_code` toe en de tekstvelden waarin links naar gebiedsaanwijzingen staan.
- **Een ambtsgebied.** Er moet een ambtsgebied zijn dat is aangemaakt vóór de publicatieversie.

Hoe je het template en het ambtsgebied aanmaakt, staat in [Publiceren inrichten](publicatie-inrichten.md).

Bij een volgende publicatie van dezelfde regeling vergelijkt de API iedere GIO met de vorige versie. Zijn de titel
en de vormen gelijk, dan wordt de bestaande GIO hergebruikt. Is er iets veranderd, dan krijgt de GIO een nieuwe
versie. GIO's die niet meer gebruikt worden, trekt de API in.

## Database

Lokaal met SQLite heeft de API de extensie SpatiaLite nodig. Hoe je SpatiaLite installeert, staat in
[Aan de slag](aan-de-slag.md).

## Het oude systeem

Er bestaat nog een ouder systeem voor gebieden: het objecttype `werkingsgebied`, het veld `werkingsgebied_code` op
beleidskeuzes en maatregelen, het endpoint `GET /source-werkingsgebieden`, de tabellen `werkingsgebieden` en
`onderverdeling` en de kolom `gebied_id`. Een publicatie gebruikt dit systeem niet meer, en het wordt uitgefaseerd.
Gebruik voor nieuw werk de objecttypen `gebied`, `gebiedengroep` en `gebiedsaanwijzing`.
