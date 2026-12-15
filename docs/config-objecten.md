# Config: objecten (`config/objects/*.yml`)

Ieder bestand in `config/objects/` beschrijft één objecttype, zoals `ambitie`, `beleidskeuze` of `maatregel`. Bij
het opstarten maakt de API daaruit de velden, Pydantic-modellen en endpoints. De map stel je in met
`OBJECT_CONFIG_PATH` (standaard `./config/objects/`).

De objecttypen staan in configuratie en niet in de code, zodat iedere provincie zelf bepaalt hoe haar beleid is
opgebouwd en welke termen ze gebruikt. De achtergrond staat in
[Configuratie per provincie](configuratie-per-provincie.md). Een stappenplan voor het toevoegen van een type of veld
staat in [Objecttype of veld toevoegen](objecttype-toevoegen.md).

> **Er is geen schemavalidatie.** Een onbekende sleutel wordt zonder melding genegeerd. Lees daarom eerst de
> [valkuilen](#valkuilen) voordat je iets aanpast.

## Opbouw van een bestand

```yaml
id: beleidsregel
object_type: beleidsregel

api:          # de endpoints
  routers: [...]

fields:       # de velden van dit type
  title: {...}

models:       # de Pydantic-modellen en hun velden
  beleidsregel_basic: {...}
```

| Sleutel | Toelichting |
|---|---|
| `id` | De id van de configuratie. Gebruik dezelfde waarde als bij `object_type` |
| `object_type` | De naam van het objecttype. Deze naam wordt opgeslagen in de kolom `object_type`, vormt het eerste deel van de objectcode (zoals `beleidsregel-12`) en wordt in `/docs` gebruikt om de endpoints te groeperen |
| `api` | De endpoints van het type, beschreven onder [`api`](#api) |
| `fields` | De velden van het type, beschreven onder [`fields`](#fields) |
| `models` | De Pydantic-modellen die uit deze velden worden opgebouwd, beschreven onder [`models`](#models) |

Alle bestanden in de map worden ingelezen, behalve bestanden waarvan de naam met `_` begint. Overige sleutels
bovenaan een bestand (zoals `sort_default_title: &sort_default_title`) zijn YAML-anchors voor hergebruik.

## `fields`

Hier staan de velden van het type. Een veld koppelt een naam en een Python-type aan een kolom uit
[`main.yml` → `columns`](config-main-yml.md#columns).

```yaml
fields:
  title:
    name: title
    type: str
    column: title
    validators:
      - id: none_to_default_value
  owner_1_id:
    name: owner_1_id
    type: uuid
    column: owner_1_id
    optional: true
```

| Sleutel | Toelichting |
|---|---|
| `name` | De naam van het veld in de API. **Deze moet gelijk zijn aan de `name` van de kolom**, omdat de waarde wordt gelezen uit het database-attribuut met die naam |
| `type` | Het Python-type van het veld: `str`, `int`, `float`, `uuid`, `datetime` of `list_str` |
| `column` | De id van de kolom in `main.yml` waarin het veld wordt opgeslagen |
| `optional` | Met `true` mag het veld `null` zijn. Standaard is een veld verplicht |
| `default` | De standaardwaarde van het veld. De waarde `none` staat voor `None` |
| `validators` | Een lijst met [validators](#validators) die de waarde controleren of omzetten |

`name`, `type` en `column` zijn verplicht. De overige sleutels zijn optioneel.

Of een veld per versie geldt of eenmaal per object (*static*), wordt bepaald door de **kolom** (`static: true` in
`main.yml`). Static velden staan in de response onder `object_statics`.

Ieder object heeft daarnaast de volgende basisvelden, die je niet zelf definieert: `object_id`, `id`, `object_type`, `code`,
`created_date`, `modified_date`, `adjust_on`, `created_by_id`, `modified_by_id`, `start_validity`,
`end_validity`. Ze zijn wel in modellen te gebruiken.

## `models`

Een model is een Pydantic-model: een selectie van velden voor een bepaald doel, zoals een lijst, een detailweergave
of een wijziging. Model-ids moeten **over alle bestanden uniek** zijn. Laat ze daarom met het objecttype beginnen.

```yaml
models:
  beleidsregel_basic:
    name: BeleidsregelBasic
    fields:
      object_id:
      code:
      title:
    services:
      next_object_version:
        to_field: next_version

  beleidsregel_patch:
    name: BeleidsregelPatch
    fields:
      title:
        default: none
        optional: true
        validators:
          - id: length
            data: {min: 3, max: 200}
          - id: plain_text
```

| Sleutel | Toelichting |
|---|---|
| `name` | De klassenaam van het model, zoals die in de OpenAPI-specificatie verschijnt |
| `fields` | De velden van het model. Een veld zonder instellingen (`title:`) neemt de definitie uit `fields` over. Per model kun je `optional`, `default` en `validators` aanpassen, maar `name`, `type` en `column` niet |
| `static_only` | Met `true` bevat het model alleen static velden, zoals de eigenaren |
| `dependency_model_ids` | De modellen die eerst moeten zijn opgebouwd, omdat dit model ze gebruikt, bijvoorbeeld via een service. Waarom dit nodig is, staat bij de [valkuilen](#valkuilen) |
| `model_validators` | Validators die het model als geheel controleren, beschreven onder [validators](#validators) |
| `services` | Extra velden die bij het ophalen worden gevuld, of acties die bij het opslaan worden uitgevoerd, beschreven onder [`services`](#services) |

Gebruikelijke modellen per type (neem ze over van een bestaand type):

| Model | Doel |
|---|---|
| `<type>_minimal` | Een zo klein mogelijke weergave van het object, voor gebruik binnen een ander object, bijvoorbeeld bij relaties |
| `<type>_basic` | De weergave in lijsten. Dit model staat ook in `model_map` in `main.yml` |
| `<type>_extended` | De weergave in lijsten binnen een module, aangevuld met de gebruikers die het object hebben aangemaakt en gewijzigd en met de eigenaren |
| `<type>_full` | De volledige weergave van één object, inclusief relaties en verrijkingen |
| `<type>_patch` | De request-body voor het wijzigen van een object in een module. Alle velden zijn optioneel en de validators zijn strenger dan bij het lezen |
| `<type>_static`, `<type>_static_post`, `<type>_static_post_validated` | Het bekijken en wijzigen van de static velden, zoals de eigenaren |
| `<type>_id` | De response na een wijziging in een module |
| `<type>_module_validate` | De velden die ingevuld moeten zijn voordat een module de status Vastgesteld kan krijgen (via `required_object_fields` in `main.yml`) |
| `<type>_publication_validate` | De velden die ingevuld moeten zijn als een module daadwerkelijk gepubliceerd wordt |
| `<type>_create`, `<type>_edit` | Het aanmaken en wijzigen van atemporele typen, die buiten modules worden beheerd |

## Validators

Veld-validators (onder `validators:` van een veld):

| Id | `data` | Werking |
|---|---|---|
| `none_to_default_value` | | Vervangt `null` door de standaardwaarde van het veld. Dit is een omzetting, geen controle |
| `not_empty` | | Weigert een lege waarde, zoals `null`, een lege tekst of een lege lijst |
| `length` | `min`, `max` | Controleert of de tekst minstens `min` en hoogstens `max` tekens lang is. Bij een optioneel veld wordt de standaardwaarde niet gecontroleerd |
| `plain_text` | | Controleert dat de tekst geen HTML bevat |
| `html` | | Controleert dat de tekst alleen toegestane HTML-tags bevat, zoals koppen, alinea's, lijsten, links, afbeeldingen en tabellen. De volledige lijst staat in de code |
| `image` | `max_width`, `max_height`, `max_kb` | Controleert de afbeeldingen (`<img>`) in de HTML. Elke afbeelding moet als base64-data zijn opgenomen en mag de opgegeven breedte, hoogte (in pixels) en bestandsgrootte (in kB) niet overschrijden |
| `filename` | | Controleert dat de waarde een bestandsnaam is die eindigt op `.pdf` en alleen letters, cijfers, `_`, `-` en `.` bevat |
| `allowed_values_list` | `allowed_values` | Controleert dat elke waarde in de lijst voorkomt in `allowed_values` |
| `object_code_allowed_type` | `allowed_object_types` | Controleert dat de objectcode (bijvoorbeeld `beleidskeuze-12`) naar een van de toegestane objecttypen verwijst |
| `object_codes_allowed_type` | `allowed_object_types` | Als `object_code_allowed_type`, maar voor een lijst met objectcodes |
| `object_code_exists` | | Controleert dat het object met deze code bestaat |
| `object_codes_exists` | | Als `object_code_exists`, maar voor een lijst met objectcodes |
| `object_codes_valid_for_module` | | Controleert dat elke code verwijst naar een object dat nu geldig is, of naar een object in dezelfde module. Een object dat de module beëindigt, telt niet mee |
| `gebiedsaanwijzing_in_text` | `allowed_code_types` | Controleert de gebiedsaanwijzingen in de tekst: elke aanwijzing heeft een tekst en een `data-code`, en die code verwijst naar een bestaand object van een toegestaan type |

Model-validators (onder `model_validators:` van een model):

| Id | `data` | Werking |
|---|---|---|
| `required_fields` | `fields`, `error_message` | Controleert dat alle velden in `fields` zijn ingevuld. Zo niet, dan volgt `error_message` |
| `not_equal_root` | `fields`, `allow_none`, `error_message` | Controleert dat de velden in `fields` allemaal een verschillende waarde hebben, zodat bijvoorbeeld niet twee keer dezelfde eigenaar is gekozen. Met `allow_none: true` mogen meerdere velden leeg zijn |

**Validators die de database raadplegen** (`object_code_exists`, `object_codes_exists`,
`object_codes_valid_for_module`, `gebiedsaanwijzing_in_text`) worden alleen uitgevoerd bij het wijzigen van een
object in een module en tijdens de module- en publicatievalidatie, en **niet** bij atemporele objecten en
static-endpoints.

Alle validators staan in `app/build/services/validators/validators.py`.

## `services`

Met `services:` op een model schakel je extra gedrag in. Een service **verrijkt** de response door bij het
ophalen een extra veld te vullen, of **voert een actie uit bij het opslaan** (op een `_patch`-model).

```yaml
services:
  foreign_keys_extender:
    fields_map:
      - to_field: created_by
        model_id: user_short
  relations:
    objects:
      - object_type: beleidskeuze
        object_id: beleidskeuze
        to_field: beleidskeuzes
        model_id: beleidskeuze_minimal
        wrapped_with_relation_data: true
```

De volgende services verrijken de response bij het ophalen:

| Service | Instellingen | Resultaat |
|---|---|---|
| `foreign_keys_extender` | `fields_map: [{to_field, model_id}]` | Voegt het object toe waarnaar een foreign-key-kolom verwijst, zoals de gebruiker achter `created_by_id`. `to_field` is de `relation_field` van de kolom (bijvoorbeeld `created_by`) |
| `static_foreign_keys_extender` | `fields_map: [{to_field, model_id}]` | Als `foreign_keys_extender`, maar voor static kolommen, zoals de eigenaren |
| `relations` | `objects: [{object_type, object_id, to_field, model_id, wrapped_with_relation_data}]` | Voegt de gerelateerde objecten van het opgegeven type toe. Met `wrapped_with_relation_data` komt ook de omschrijving van elke relatie in de response |
| `join_objects` | `to_field`, `from_field` | Voegt de objecten toe waarvan de codes in `from_field` staan |
| `join_documents` | `to_field`, `from_field` | Voegt de documenten toe waarvan de codes in `from_field` staan |
| `join_gebiedengroepen` | `to_field`, `from_field` | Voegt de gebiedengroep toe waarvan de code in `from_field` staat |
| `join_gebiedsaanwijzingen` | `to_field`, `to_model`, `from_fields`, `columns` | Voegt de gebieden toe achter de gebiedsaanwijzingen in de tekstvelden `from_fields`. Werkt alleen in modellen die één object teruggeven, zoals een detailweergave |
| `join_hoofdlijnen` | `to_field`, `from_fields` | Voegt de hoofdlijnen toe waarvan de codes in `from_fields` staan |
| `join_werkingsgebieden` | `to_field`, `model_id`, `from_field` | Voegt het werkingsgebied uit het oude geosysteem toe |
| `resolve_child_objects_via_hierarchy_listener` | `to_field` | Voegt de objecten toe die dit object als `hierarchy_code` hebben, oftewel de onderliggende objecten |
| `next_object_version` | `to_field` | Voegt de eerstvolgende nieuwere versie van het object toe die op dit moment geldig is, als die er is. Bij een oude versie zie je zo welke versie haar heeft vervangen |
| `public_revisions` | `to_field` | Voegt de versies van het object toe die in lopende modules openbaar zijn |
| `related_files` | `to_field` | Voegt de bestanden toe die aan het object zijn gekoppeld |
| `werkingsgebied_related_objects` | `to_field` | Voegt de objecten toe die dit werkingsgebied gebruiken |
| `insert_assets` | `fields` | Zet de afzonderlijk opgeslagen afbeeldingen terug in de HTML van deze velden |
| `get_image` | `fields` | Zet de afzonderlijk opgeslagen afbeelding terug in deze afbeeldingsvelden |

De volgende services voeren een actie uit bij het opslaan en horen op het `_patch`-model:

| Service | Instellingen | Actie |
|---|---|---|
| `extract_assets` | `fields` | Haalt de base64-afbeeldingen uit de HTML van deze velden en slaat ze afzonderlijk op. In de tekst komt een verwijzing (`[ASSET:<id>]`) in de plaats |
| `store_image` | `fields` | Slaat de afbeelding in deze velden afzonderlijk op |
| `change_area` | `fields` | Legt een kopie van de gekozen geometrie vast in de tabel `areas` |

Gebruikt een service een ander model (`model_id`, `to_model`), neem dat model dan op in `dependency_model_ids`.

Technisch werkt het als volgt: een build-listener (`app/build/events/create_model_event_listeners.py`) voegt het
veld aan het model toe, en een API-listener (`app/api/events/listeners/`) vult het bij ieder request. Een nieuwe
service bouw je op dezelfde manier: met beide listeners, geregistreerd in `BuildContainer` en `ApiContainer`. Hoe
de twee eventsystemen werken, lees je in [Architectuur](architectuur.md#events).

## `api`

Hier staan de endpoints van het type. Ieder endpoint heeft een `resolver`, die de werking bepaalt, en
`resolver_data` met instellingen. Het pad is `prefix` + `resolver_data.path`.

```yaml
api:
  routers:
    - prefix: /beleidsregels
      endpoints:
        - resolver: valid_list_lineages
          resolver_data:
            path: /valid
            response_model: beleidsregel_basic
            allowed_filter_columns: [title, weblink]
            sort: *sort_default_title
```

De volgende resolvers zijn beschikbaar voor objecttypen:

| Resolver | Methode | Padparameters | `resolver_data` | Werking |
|---|---|---|---|---|
| `valid_list_lineages` | GET | | `response_model`, `sort`, `allowed_filter_columns` | Geeft van elk object de versie die nu geldig is |
| `valid_list_lineage_tree` | GET | `{lineage_id}` | `response_model`, `sort`, `allowed_filter_columns` | Geeft alle vastgestelde versies van één object, ongeacht hun geldigheid |
| `object_latest` | GET | `{lineage_id}` | `response_model` | Geeft de laatst vastgestelde versie van één object, ook als die nog niet of niet meer geldig is |
| `object_version` | GET | `{object_uuid}` | `response_model` | Geeft één specifieke versie, op basis van haar UUID |
| `get_object_static` | GET | `{lineage_id}` | `response_model` | Geeft de static velden van een object, zoals de eigenaren |
| `edit_object_static` | POST | `{lineage_id}` | `request_model`, `result_model` | Wijzigt de static velden van een object |
| `list_relations` | GET | `{lineage_id}` | | Geeft de relaties van een object |
| `overwrite_relations` | PUT | `{lineage_id}` | `allowed_object_types_relations` | Vervangt alle relaties van een object door de meegestuurde lijst |
| `module_patch_object` | PATCH | `{module_id}`, `{lineage_id}` | `request_model`, `response_model` | Wijzigt een object binnen een module. Dit levert een nieuwe conceptversie op |
| `module_object_latest` | GET | `{module_id}`, `{lineage_id}` | `response_model` | Geeft de nieuwste versie van een object binnen een module |
| `module_object_version` | GET | `{module_id}`, `{object_uuid}` | `response_model`, `minimum_status`, `require_auth` (standaard `true`) | Geeft één specifieke versie binnen een module. Met `minimum_status` is de versie pas zichtbaar als de module die status heeft bereikt, en met `require_auth: false` is het endpoint openbaar |
| `module_list_lineage_tree` | GET | `{module_id}`, `{lineage_id}` | `response_model`, `sort`, `allowed_filter_columns` | Geeft alle versies van een object binnen een module |
| `list_active_module_objects` | GET | `{lineage_id}` | | Geeft de lopende modules waarin het object wordt gewijzigd, met de nieuwste versie per module |
| `atemporal_create_object` | POST | | `request_model`, `response_model` | Maakt een atemporeel object aan |
| `atemporal_edit_object` | POST | `{lineage_id}` | `request_model` | Wijzigt een atemporeel object |
| `atemporal_delete_object` | DELETE | `{lineage_id}` | | Verwijdert een atemporeel object |
| `object_related_files_list`, `object_related_files_upload`, `object_related_files_delete` | GET, POST, DELETE | | | Geeft, uploadt en verwijdert de bestanden die aan een object zijn gekoppeld |
| `input_geo_use_werkingsgebied` | PATCH | `{module_id}`, `{lineage_id}`, `{input_geo_werkingsgebied_uuid}` | `target_object_type` | Koppelt binnen een module een aangeleverd werkingsgebied (`input_geo_*`) aan een object, zoals beschreven in [Geo en werkingsgebieden](geo-werkingsgebieden.md) |
| `list_acknowledged_relations`, `request_acknowledged_relation`, `edit_acknowledged_relation` | | | | Verouderd. Bouw hier niet op voort |

## Bestaande objecttypen

| Type | Soort | Omschrijving |
|---|---|---|
| `ambitie` | module | De ambities: de bovenste laag van de omgevingsvisie |
| `beleidsdoel` | module | De beleidsdoelen die een ambitie uitwerken. Aan een beleidsdoel kun je bestanden koppelen |
| `beleidskeuze` | module | De beleidskeuzes, met de meeste tekstvelden en koppelingen met gebieden |
| `beleidsregel` | module | De beleidsregels |
| `maatregel` | module | De maatregelen in een programma. Dit is het meest uitgebreide type en daarmee een goed voorbeeld |
| `gebiedsprogramma` | module | De gebiedsprogramma's, met een afbeelding |
| `document` | module | Documenten in de vorm van een PDF-bestand |
| `visie_algemeen` | module | De algemene teksten van de omgevingsvisie |
| `programma_algemeen` | module | De algemene teksten van een programma |
| `gebied` | module | Gebieden, elk met een geometrie |
| `gebiedengroep` | module | Groepen van gebieden uit één werkingsgebied |
| `gebiedsaanwijzing` | module | Gebiedsaanwijzingen volgens de DSO-waardelijsten |
| `werkingsgebied` | module | Werkingsgebieden uit het oude geosysteem, dat wordt uitgefaseerd |
| `nationaal_belang` | atemporeel | De nationale belangen |
| `wettelijke_taak` | atemporeel | De wettelijke taken |
| `verplicht_programma` | atemporeel | De verplichte programma's |

*Module*-typen worden gewijzigd via [modules](modules.md). *Atemporele* typen hebben geen versies en worden direct
aangemaakt, gewijzigd en verwijderd.

## Valkuilen

- **Typfouten in sleutels** worden niet gemeld. Controleer in `/docs` of de endpoints en velden er zijn zoals
  verwacht.
- **Model-ids zijn globaal.** Twee keer hetzelfde id geeft een fout bij het opstarten.
- **Een ontbrekende `dependency_model_ids`** geeft een fout bij het opstarten. Afhankelijk van de volgorde waarin
  de bestanden worden ingelezen, kan het toevallig goed gaan en op een andere machine niet. Neem daarom ieder
  gebruikt model altijd op.
- **Een veld-`name` die afwijkt van de kolom-`name`** zorgt ervoor dat het veld leeg blijft.
- **Een ontbrekende `nullable`** in `main.yml` levert een NOT NULL-kolom op.
- **Een nieuw type moet ook in `main.yml` worden geregistreerd** (`model_map`, `allowed_object_types`,
  `required_object_fields`, …), anders ontbreekt het zonder melding in zoekresultaten, lijsten en validatie. Waar je het
  overal registreert, staat in [Objecttype of veld toevoegen](objecttype-toevoegen.md).
- **Een `static_only`-model** heeft minstens één static veld of een `static_foreign_keys_extender` nodig.
- **Een `services:`-sleutel** werkt alleen voor het model waarin hij staat. Voor een veld in zowel `_full` als
  `_basic` neem je hem in beide op.
- Bij twijfel is de code leidend: `app/build/services/` (inlezen en bouwen), `app/build/events/` (services) en
  `app/build/endpoint_builders/` (resolvers).
