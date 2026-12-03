# Domeinen

De code die tijdens requests wordt uitgevoerd, staat in `app/api/domains/` en is verdeeld over zes domeinen.

| Domein | Onderwerp | Meer informatie |
|---|---|---|
| `objects` | Vastgestelde beleidsobjecten: opvragen, versies, relaties en eigenaren | Dit document |
| `modules` | Het redactieproces: wijzigingen voorbereiden in modules | [Modules](modules.md) |
| `publications` | Publicatiepakketten maken voor het DSO | [Publicaties](publicaties.md) |
| `users` | Inloggen en gebruikersbeheer | [Gebruikers en rechten](gebruikers-en-rechten.md) |
| `werkingsgebieden` | Geografische gegevens en werkingsgebieden | [Geo en werkingsgebieden](geo-werkingsgebieden.md) |
| `others` | Bestanden, zoeken, relatiegraaf en hoofdlijnen | Dit document |

## Opbouw van een domein

Alle domeinen hebben dezelfde indeling:

```
app/api/domains/<domein>/
├── endpoints/        # één bestand per endpoint
├── repositories/     # databasequeries
├── services/         # logica die door meerdere endpoints wordt gebruikt
├── types.py          # Pydantic-modellen voor requests en responses
└── dependencies.py   # FastAPI-dependencies
```

De handlers worden niet met decorators geregistreerd, maar gekoppeld via de configuratie en een endpoint-builder in
`app/build/endpoint_builders/<domein>/`. Hoe je zo een endpoint terugvindt, lees je in
[Architectuur](architectuur.md#een-endpoint-vinden).

## Objectversies

Beleidsobjecten, zoals ambities, beleidskeuzes en maatregelen, worden nooit overschreven: iedere wijziging levert
een nieuwe versie op. Een beleidsobject bestaat daarom uit twee lagen: **het object zelf** en **zijn versies**.
Daarvoor zijn drie tabellen:

| Tabel | Inhoud | Sleutel |
|---|---|---|
| `object_statics` | Het object zelf: één rij per object, met de gegevens die voor alle versies gelden | `code` |
| `objects` | Iedere versie die is opgenomen in het beleid | `id` (UUID) |
| `module_objects` | Iedere conceptversie binnen een module | `id` (UUID) |

Alle objecttypen delen deze tabellen. De kolom `object_type` geeft aan om welk type het gaat. Welke kolommen er
verder zijn, wordt bepaald door `config/main.yml`.

### Het object zelf: `object_statics`

Een rij in `object_statics` legt vast dat een object bestaat. Die rij ontstaat zodra het object voor het eerst wordt
aangemaakt, meestal met `add-new-object` in een module. Op dat moment krijgt het object ook zijn volgnummer en
`code`, bijvoorbeeld `maatregel-12`. Het object bestaat dan al, ook als er nog geen geldende versie van is.

Je kunt het vergelijken met statische velden van een klasse, die voor iedere instantie gelijk zijn. Zo zijn de
gegevens in `object_statics` voor iedere versie van het object gelijk. Hier staan gegevens die je voor het object als
geheel beheert en waarvan geen versiegeschiedenis nodig is. Op dit moment zijn dat de betrokken gebruikers:
eigenaren (`owner_1_id` tot en met `owner_3_id`), portefeuillehouder (`portfolio_holder_1_id`) en opdrachtgever
(`client_1_id`). De eigenaren bepalen onder meer wie het object in een module mag bewerken.

Je wijzigt deze gegevens met `POST /<type>/static/{lineage_id}`. Een kolom komt in `object_statics` terecht als hij in `config/main.yml` de
instelling `static: true` heeft, zoals beschreven in [Config: `main.yml`](config-main-yml.md#columns).

Omdat `code` als enkele kolom het object uniek aanduidt, koppel je versies en andere tabellen eenvoudig aan het
object, zonder de combinatie van `object_type` en `object_id`. `cached_title` is een kopie van de laatste titel,
zodat je een object kunt tonen zonder eerst de versies op te halen.

### Versies

Deze begrippen kom je tegen bij objecten en hun versies:

| Begrip | Betekenis | Voorbeeld |
|---|---|---|
| `object_type` | Het objecttype | `maatregel` |
| `object_id` / `lineage_id` | Volgnummer van het object binnen zijn type. In paden heet dit `lineage_id` | `12` |
| `code` | Unieke aanduiding van een object over alle versies heen: `<object_type>-<object_id>`. Primaire sleutel van `object_statics` | `maatregel-12` |
| `id` / `object_uuid` | Unieke aanduiding van één **versie** | `3f2a…` |
| `adjust_on` | Het `id` van de vorige versie, waarmee een keten van versies ontstaat | |
| `start_validity` / `end_validity` | Begin en einde van de geldigheid | |

Een object is **geldig** in de versie die het nieuwst is van alle versies waarvan `start_validity` in het verleden
ligt en `end_validity` leeg is of in de toekomst ligt. Daarom heten de lijst-endpoints `/valid`.

Nieuwe versies in `objects` ontstaan alleen wanneer een module na de publicatie wordt afgerond, zoals beschreven
in [Modules](modules.md). Een uitzondering vormen de **atemporele objecten**, zoals `nationaal_belang`,
`wettelijke_taak` en `verplicht_programma`. Deze worden zonder module direct aangemaakt, gewijzigd en verwijderd.

## `objects`

De endpoints per objecttype komen uit `config/objects/<type>.yml`. Voor maatregel zijn dat onder meer:

| Endpoint | Omschrijving |
|---|---|
| `GET /maatregelen/valid` | Alle geldige maatregelen |
| `GET /maatregelen/valid/{lineage_id}` | Alle geldige versies van één maatregel |
| `GET /maatregelen/latest/{lineage_id}` | De nieuwste versie |
| `GET /maatregelen/version/{object_uuid}` | Een specifieke versie |
| `GET`/`PUT /maatregelen/relations/{lineage_id}` | Relaties met andere objecten |
| `GET`/`POST /maatregel/static/{lineage_id}` | Eigenaren en andere statische gegevens |

Daarnaast zijn er twee algemene endpoints:

- `GET /objects/valid` geeft de nieuwste geldige objecten van alle typen.
- `GET /objects/valid/count` geeft het aantal objecten per type.

In `services/` staan vooral de *verrijkingen*: services die extra velden in de response vullen, zoals gekoppelde
objecten, documenten, de volgende versie of onderliggende objecten. Ze worden ingeschakeld via `services:` in de
objectconfiguratie, zoals beschreven in [Config: objecten](config-objecten.md#services).

**Relaties** (`relations`) zijn symmetrisch: een relatie van A naar B is ook een relatie van B naar A.
*Acknowledged relations*, relaties die door de andere kant bevestigd moeten worden.

## `others`

| Onderdeel | Omschrijving |
|---|---|
| Bestanden (`/storage-files`) | PDF-bestanden uploaden en downloaden. Bestanden worden opgeslagen in de database (`storage_files`) en ontdubbeld op checksum. PDF-bestanden met niet-toegestane metadata, zoals een auteur, worden geweigerd |
| Objectbestanden | Koppelt bestanden aan een object (`object_related_files`). Je schakelt dit per objecttype in |
| Zoeken (`/search`) | Zoeken in geldige objecten en in moduleobjecten met een openbare status |
| Graaf (`/full-graph`, `/object-graph`) | De relaties tussen objecten als graaf |
| Hoofdlijnen | Hoofdlijnen beheren en doorzoeken. Objecten kunnen hiernaar verwijzen |

## Afbeeldingen (assets)

Iedere wijziging aan een moduleobject levert een nieuwe rij op met alle velden, ook de velden die niet zijn
veranderd. Stonden afbeeldingen in de tekst zelf, dan werd bij het aanpassen van alleen de titel de hele tekst met
alle afbeeldingen gekopieerd, en liep iedere versie op tot vele megabytes. Daarom slaat de API afbeeldingen apart op
in de tabel `assets`, en bewaart de versie alleen een verwijzing.

Bij het opslaan van een moduleobject haalt de API de afbeeldingen uit de HTML-velden en zet er een verwijzing
`[ASSET:<uuid>]` voor in de plaats. Een los afbeeldingsveld bevat alleen het `id` van de asset. Assets worden
ontdubbeld op hash, zodat een afbeelding maar één keer wordt opgeslagen, hoeveel versies er ook naar verwijzen. Bij het
ophalen zet de API de afbeeldingen weer terug, zodat je als gebruiker van de API daar niets van merkt.

Je schakelt dit per veld in met de services `extract_assets` en `insert_assets` voor HTML-velden, en `store_image`
en `get_image` voor losse afbeeldingsvelden.
