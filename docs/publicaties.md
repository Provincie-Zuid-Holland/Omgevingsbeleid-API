# Publicaties

Het publicatiesysteem zet de inhoud van een module om in een officieel publicatiepakket (STOP/TPOD, als zip-bestand)
voor het Digitaal Stelsel Omgevingswet (DSO) en de Landelijke Voorziening Bekendmaken en Beschikbaarstellen (LVBB).
De code staat in `app/api/domains/publications/`, de tabellen in `app/core/tables/publications.py`. Het
samenstellen van de DSO-bestanden zelf gebeurt in de afzonderlijke bibliotheek
[Omgevingsbeleid-DSO](https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-DSO).

> De API levert pakketten **niet** zelf aan bij de LVBB. Je downloadt het zip-bestand, levert het aan met een apart
> aanleverproces, zoals VLTrader van Enable-U, en uploadt daarna het resultaatrapport in de API. Hoe dat gaat, staat
> in de [werkwijze](#werkwijze).

## Begrippen

| Begrip | Omschrijving | Endpoints |
|---|---|---|
| **Template** | Bepaalt hoe objecten tot een document worden samengevoegd: een Jinja2-sjabloon voor de tekst (`text_template`) en sjablonen per objecttype (`object_templates`). Iedere provincie stelt haar eigen templates op. Ze staan in de database, niet in de code | `/publication-templates` |
| **Environment** | Een doelomgeving, bijvoorbeeld de pre-productie- of productieomgeving van de LVBB. Heeft een `code` (gebruikt voor de [KOOP-instellingen](configuratie-omgevingsvariabelen.md#publicaties-en-koop)) en houdt bij `has_state` de *state* bij | `/publication-environments` |
| **Act** | Het juridische werk (de regeling), met FRBR-identificatie | `/publication-acts` |
| **AOJ** | Het ambtsgebied (area of jurisdiction) | `/publication-aoj` |
| **Publication** | De combinatie van een module, template, environment en act, met een documenttype (`omgevingsvisie` of `programma`) en een procedure (ontwerp of definitief) | `/publications` |
| **Version** | Een concrete versie van een publicatie op basis van een modulestatus, met besluitgegevens en bijlagen | `/publication-versions` |
| **Package** | Het samengestelde zip-bestand. Een *validatiepakket* is bedoeld om te testen, een *publicatiepakket* is de echte aanlevering | `/publication-act-packages` |
| **Report** | Het resultaatrapport van de LVBB dat je weer uploadt | `/publication-act-reports` |
| **Announcement** | Een kennisgeving (bijvoorbeeld van terinzagelegging), met eigen pakketten en rapporten | `/publication-announcements` |

## Werkwijze

1. Zorg dat er een environment en een ambtsgebied zijn, en per documenttype een template en een act. Bij een nieuwe
   installatie zet je die eerst op. Hoe dat gaat en wanneer je ze later aanpast, staat in
   [Publiceren inrichten](publicatie-inrichten.md).
2. Maak een publicatie aan voor een module.
3. Maak een versie aan, gekoppeld aan een modulestatus, en vul die in (besluittekst, datums en bijlagen).
4. Maak eventueel een PDF-voorbeeld met `POST /publication-versions/{version_id}/pdf_export`. Hiervoor wordt de
   besluitpreviewservice van KOOP gebruikt.
5. Valideer (`GET /publication-act-packages/{version_id}/validate`) en maak een pakket
   (`POST /publication-versions/{version_id}/packages`). Bij het maken van een pakket gebeurt het
   volgende.
   - De objecten uit de module worden met het template omgezet naar tekst.
   - De geografische gegevens, documenten en afbeeldingen worden verzameld.
   - De validatieregels worden uitgevoerd. Welke dat zijn, stel je in met `validate_rules.publication`, zoals
     beschreven in [Config: `main.yml`](config-main-yml.md#validate_rules).
   - De `dso`-bibliotheek stelt het zip-bestand samen.
6. Download het zip-bestand met `GET /publication-act-packages/{act_package_id}/download`.
7. Lever het zip-bestand aan bij de LVBB. De API doet dit niet zelf, dus hiervoor heb je een apart aanleverproces
   nodig. De LVBB neemt pakketten alleen aan via Digikoppeling (ebMS 2.0), zoals beschreven in
   [Aansluiten leveringsverzoek](https://developer.omgevingswet.overheid.nl/publish/pages/180140/bhkv-eto-aansluiten-leveringsverzoek-v0-2_1-1-.pdf)
   van KOOP.
   Daarvoor gebruik je software die Digikoppeling ondersteunt. Zuid-Holland gebruikt bijvoorbeeld VLTrader van
   Enable-U. Dat proces levert het pakket aan en ontvangt het resultaatrapport van de LVBB. Voor een aansluiting op
   de LVBB neem je contact op met KOOP.
8. Upload het rapport (`POST /publication-act-packages/{act_package_id}/report`).
9. Is het rapport van de definitieve publicatie geslaagd, rond dan de module af (`POST /modules/{module_id}/complete`)
   met de inwerkingtredingsdatum als `start_validity`. Zo komt `objects` overeen met het gepubliceerde beleid. Meer
   hierover staat bij [Modules: Afronden](modules.md#afronden).

## State en vergrendeling

Alleen de eerste publicatie van een regeling is een volledig document. Iedere volgende publicatie is een wijziging
daarop. Het blijft hetzelfde juridische werk, het krijgt een nieuwe versie en het bevat alleen wat er veranderd is.
Het landelijke systeem herkent de onderdelen van een regeling aan hun identificatie. Dat geldt voor de act, de
geografische informatieobjecten (GIO's), de documenten, de tekstonderdelen en de OW-objecten. Een wijziging moet
dezelfde identificaties gebruiken als de vorige keer.

Daarvoor moet de API weten wat er de vorige keer is aangeleverd. Daarom houdt iedere environment met `has_state`
een **state** bij. Dat is een momentopname van wat er op die environment is gepubliceerd, met alle identificaties.
Iedere environment is een aparte landelijke database met een eigen geschiedenis, dus iedere environment heeft een
eigen state.

Een state bouwt altijd voort op precies één vorige state en kan niet splitsen of samenvoegen. Of een publicatie is
gelukt, weet je pas als het rapport binnen is, en tot die tijd weet de API niet waarop de volgende publicatie moet
voortbouwen. Daarom gaat de environment zolang op slot.

- Een publicatiepakket levert een **nieuwe** state op, die nog niet actief is. De environment wordt daarbij
  **vergrendeld**.
- Een geslaagd rapport maakt de nieuwe state actief en ontgrendelt de environment.
- Een mislukt rapport ontgrendelt de environment, waarbij de vorige state geldig blijft.

Een state wordt als één JSON-veld in de database bewaard. Verandert de manier waarop de API of de DSO-code de
gegevens modelleert, dan verandert ook de vorm van de state. In de database kan dan nog een state in een oudere vorm
staan, bijvoorbeeld versie 5, terwijl de code met versie 8 werkt. Een databasemigratie zet de inhoud van zo'n
JSON-veld niet om.

Daarom heeft de state versies (`services/state/versions/`). Een opgeslagen state wordt gelezen met precies
de versie waarin hij is geschreven, en daarna door *upgraders* stap voor stap omgezet naar de nieuwste versie. De
nieuwste versie loopt altijd gelijk met hoe de code de gegevens nu modelleert. De rest van de code werkt dus alleen
met die vorm en hoeft geen rekening te houden met hoe een state er vroeger uitzag.

**Een versie die al in gebruik is, wordt daarom nooit meer aangepast.** Een aangepaste versie leest de opgeslagen
states verkeerd, en de volgende publicatie bouwt dan voort op foute gegevens. Dat is achteraf niet te herstellen.
Moet de state veranderen, voeg dan een nieuwe versie met een upgrader toe en registreer die in
`publication_container.py`. Volg daarbij precies de manier waarop de vorige versie is toegevoegd.

## Instellingen

| Instelling | Doel |
|---|---|
| `PUBLICATION_KOOP__<CODE>__*` | API-sleutel en URL's van de KOOP-services per environment. Deze zijn nodig voor PDF-voorbeelden en renvooi |
| `PUBLICATION_OW_DATASET`, `PUBLICATION_OW_GEBIED` | Aanduidingen in de OW-bestanden |
| `PUBLICATION_PDF_EXPORT_TIMEOUT_SECONDS` | Time-out van de PDF-service |
| `publication.*_defaults` in `config/main.yml` | Standaardteksten en metadata voor nieuwe acts, besluiten en kennisgevingen, beschreven in [Config: `main.yml`](config-main-yml.md#publication) |

De KOOP-instellingen per environment staan in
[Omgevingsvariabelen](configuratie-omgevingsvariabelen.md#publicaties-en-koop).

## Templates

In de API staat het beleid als losse objecten, zoals ambities, beleidsdoelen, beleidskeuzes en maatregelen, en de
algemene tekst van de visie of het programma. Zo kun je ieder object afzonderlijk bewerken, versioneren en opvragen.
Het landelijke systeem verwacht echter één document. Dat is een regeling met hoofdstukken, koppen, vaste tekst en een
vaste volgorde.

Een template legt vast hoe de losse objecten samen dat document vormen. Het bepaalt welke objecten erin komen, in
welke volgorde en groepering ze staan, welke velden van een object zichtbaar zijn en welke tekst eromheen staat. Zo
kun je bijvoorbeeld de beleidskeuzes onder hun beleidsdoel zetten. Een omgevingsvisie bevat andere objecten dan een
programma, en iedere provincie deelt haar documenten anders in. Daarom staan templates in de database en niet in de
code. Je beheert ze per installatie via `/publication-templates`.

Een template beschrijft het document in twee lagen, die allebei een
[Jinja2](https://jinja.palletsprojects.com/)-sjabloon zijn.

- **`text_template`** is het geraamte van het hele document, met de hoofdstukken, de vaste tekst en de volgorde van
  de objecten. Per objecttype krijgt het sjabloon een lijst met objecten, bijvoorbeeld `ambitie`, waarover je kunt
  lussen, sorteren en filteren. Op de plek waar een object moet komen, zet je `<object code="{{ o.code }}" />`.
- **`object_templates`** bepaalt per objecttype hoe één object eruitziet. Het object heet daarin `o`, bijvoorbeeld
  `<h2>{{ o.title }}</h2>{{ o.description }}`. Bij het maken van het pakket wordt iedere `<object>`-tag vervangen
  door het object, opgemaakt met het sjabloon van zijn type. Met `template_name="..."` op de tag kies je een ander
  sjabloon uit `object_templates`.

Welke objecten en velden de sjablonen krijgen, bepaal je met twee velden.

- **`object_types`** bevat de objecttypen die in het document thuishoren.
- **`object_field_map`** bevat per objecttype de velden die worden opgehaald. Andere velden zijn in de sjablonen niet
  beschikbaar. Velden als `code`, `object_type` en `hierarchy_code` zijn er altijd.

Een template hoort bij één `document_type`, namelijk `omgevingsvisie` of `programma`. Een minimaal voorbeeld staat in
[Publiceren inrichten](publicatie-inrichten.md#4-template).

De veldnamen zijn dezelfde als in de objectconfiguratie, in snake_case, zoals `title` en `description`. Een
onbekende of verkeerd gespelde veldnaam geeft in Jinja2 geen foutmelding maar lege tekst. Ontbreekt er een onderdeel
in het document, controleer dan eerst de veldnamen in het template en `object_field_map`.

Pas je een template aan, dan wordt de oude inhoud niet bewaard. Het volgende pakket van iedere publicatie die het
template gebruikt, gebruikt meteen de nieuwe inhoud. Wanneer je beter een nieuw template kunt maken, staat in
[Publiceren inrichten](publicatie-inrichten.md#later-aanpassen).
