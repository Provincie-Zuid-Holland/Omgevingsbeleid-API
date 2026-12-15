# Config: `main.yml`

`config/main.yml` is de hoofdconfiguratie. Hierin staan de databasekolommen voor beleidsobjecten, de
validatieregels, alle endpoints die niet bij één objecttype horen, de rollen en de standaardwaarden voor
publicaties. Het pad stel je in met `MAIN_CONFIG_FILE` (standaard `./config/main.yml`).

De objecttypen zelf staan in aparte bestanden, die worden beschreven in [Config: objecten](config-objecten.md). De reden dat dit in
configuratie staat en niet in de code, is uitgelegd in [Configuratie per provincie](configuratie-per-provincie.md).

> **Er is geen schemavalidatie.** Een sleutel die de code niet kent, wordt zonder melding genegeerd, zodat een
> typfout in een sleutelnaam niet opvalt. Een onbekend model-id of resolver-id geeft wel een fout bij het opstarten.

Het bestand wordt bij het opstarten ingelezen, dus na een wijziging moet de API opnieuw starten. `make run` doet
dat automatisch.

## Overzicht

| Sleutel | Doel |
|---|---|
| [`columns`](#columns) | Alle databasekolommen die objecttypen kunnen gebruiken |
| [`validate_rules`](#validate_rules) | Instellingen van de validatieregels voor modules en publicaties |
| [`model_map`](#model_map) | Het model per objecttype in lijsten met verschillende typen |
| [`api`](#api) | De algemene endpoints (gebruikers, modules, publicaties, zoeken, …) |
| [`users_permissions`](#users_permissions) | Rollen en hun permissies |
| [`publication`](#publication) | Standaardwaarden voor publicaties |

## `columns`

Hier definieer je iedere kolom die een objecttype kan gebruiken. Omdat alle objecttypen dezelfde tabellen delen,
bestaat een kolom voor alle typen. Een type gebruikt de kolom alleen als die in zijn `fields` voorkomt.

```yaml
columns:
  title:
    name: title
    type: str
    nullable: true

  owner_1_id:
    name: owner_1_id
    type: user_uuid
    type_data:
      relation_field: owner_1
    nullable: true
    static: true
```

| Sleutel | Verplicht | Standaard | Toelichting |
|---|---|---|---|
| `name` | ja | | Naam van de databasekolom en van het attribuut in Python, in snake_case |
| `type` | ja | | Het kolomtype. De mogelijke waarden staan in de tabel hieronder |
| `type_data.relation_field` | bij relatietypen | | Naam van de relatie in SQLAlchemy, bijvoorbeeld `owner_1` voor `owner_1_id` |
| `nullable` | nee | **`false`** | Zonder `nullable: true` wordt de kolom NOT NULL |
| `static` | nee | `false` | Met `true` komt de kolom in `object_statics`: één waarde per object in plaats van per versie. Bedoeld voor bijvoorbeeld eigenaren |

De volgende kolomtypen zijn beschikbaar:

| `type` | Databasetype | Bijzonderheden |
|---|---|---|
| `str` | Unicode (onbeperkt) | |
| `str_25`, `str_35` | Unicode(25), Unicode(35) | |
| `int` | Integer | |
| `datetime` | DateTime | |
| `uuid` | UUID | |
| `object_uuid` | UUID | |
| `json` | JSON | Voor lijsten, bijvoorbeeld lijsten met codes |
| `object_code` | Unicode(35), FK naar `object_statics.code` | Verwijzing naar een ander object. Heeft `relation_field` nodig |
| `user_uuid` | UUID, FK naar `users.id` | Verwijzing naar een gebruiker. Heeft `relation_field` nodig |
| `area_id` | UUID, FK naar `areas.id` | Verwijzing naar een geometrie |
| `file_id` | UUID, FK naar `storage_files.id` | Verwijzing naar een geüpload bestand |
| `werkingsgebied_id` | UUID, FK naar `werkingsgebieden.id` | Onderdeel van het oude geosysteem en wordt niet meer gebruiken |

Ieder object heeft daarnaast vaste basiskolommen, die niet in `columns` thuishoren: `object_id`, `id`, `object_type`,
`code`, `created_date`, `modified_date`, `adjust_on`, `created_by_id`, `modified_by_id`, `start_validity` en
`end_validity` (`app/build/objects/columns.py`). Een kolom met dezelfde naam geeft een fout.

> Een nieuwe of gewijzigde kolom heeft altijd een **Alembic-migratie** nodig. Hoe je die maakt,
> staat in [Objecttype of veld toevoegen](objecttype-toevoegen.md).

Een aantal kolommen wordt rechtstreeks door de Python-code gebruikt, zoals `title`, `description`,
`hierarchy_code` en `owner_1_id` tot en met `owner_3_id`. Hernoem of verwijder deze niet.

## `validate_rules`

Welke controles er bestaan, ligt vast in de code. In dit blok bepaal je welke velden en objecttypen ze controleren.

**`validate_rules.module`** wordt uitgevoerd bij `GET /modules/{module_id}/validate` en voordat een module naar
`Vastgesteld` gaat:

| Regel | Instellingen | Controleert |
|---|---|---|
| `required_object_fields` | `{object_type: model_id}` | Of ieder object in de module geldig is volgens het opgegeven model (meestal `<type>_module_validate`) |
| `forbidden_html_tags` | `fields`, `forbidden_html_tags` | Geen verboden HTML-tags (bijvoorbeeld `h1`) in deze velden |
| `forbid_empty_html_nodes` | `fields`, `html_void_elements`, `allowed_empty_when_sole_child` | Geen lege HTML-elementen |
| `check_empty_area_designation_text` | `fields` | Geen lege gebiedsaanwijzing-markeringen in de tekst |
| `area_designation_ref_check` | `object_type`, `ref_type_field`, `ref_group_field` | Geldige combinatie van type en groep bij gebiedsaanwijzingen |
| `hoofdlijnen_check` | `field`, `allowed_object_types` | Verwijzingen naar hoofdlijnen kloppen |
| `themas_check` | `field` | Alleen geldige thema's worden gebruikt |
| `require_existing_hierarchy_code` | `field` | Het bovenliggende object (`hierarchy_code`) bestaat |
| `newest_input_geo_onderverdeling_used` | `object_type`, `field` | Een gebied gebruikt de nieuwste versie van de geometrie (waarschuwing) |

**`validate_rules.publication`** wordt uitgevoerd bij het maken van een publicatiepakket:

| Regel | Instellingen |
|---|---|
| `required_object_fields` | `{document_type: {object_type: model_id}}`, per `omgevingsvisie`/`programma` |
| `forbidden_html_tags` | `fields`, `forbidden_html_tags` |
| `bill_compact_forbidden_tags` | `fields`, `forbidden_tags` (voor de besluittekst) |
| `hoofdlijnen_check` | `field`, `allowed_object_types` |
| `themas_check` | `field` |

```yaml
validate_rules:
  module:
    required_object_fields:
      ambitie: ambitie_module_validate
      maatregel: maatregel_module_validate
  publication:
    required_object_fields:
      programma:
        maatregel: maatregel_publication_validate
```

Een objecttype dat niet onder `required_object_fields` staat, wordt **niet** gecontroleerd. De opgegeven
model-ids moeten bestaan, anders start de API niet.

## `model_map`

Per objecttype het model dat wordt gebruikt in lijsten waarin verschillende typen door elkaar staan:

```yaml
model_map: &model_map
  ambitie: ambitie_basic
  maatregel: maatregel_basic
```

Het anchor `&model_map` wordt in `api` gebruikt bij `search`, `list_module_objects` en `list_all_latest_objects`
(`model_map: *model_map`). Ieder objecttype hoort hier te staan, anders ontbreekt het in die lijsten.

## `api`

Hier staan de endpoints die niet bij één objecttype horen. De opbouw is gelijk aan die in de objectbestanden:

```yaml
api:
  routers:
    - prefix: /users
      endpoints:
        - resolver: list_users
          resolver_data:
            sort:
              default:
                column: name
                order: asc
              allowed_columns: [name, email]
        - resolver: create_user
          resolver_data:
            allowed_roles:
              - "Behandelend Ambtenaar"
              - "Regisseur Omgevingsbeleid"
    - prefix: /users/{user_uuid}
      endpoints:
        - resolver: reset_user_password
          resolver_data:
            path: /reset-password
```

| Sleutel | Toelichting |
|---|---|
| `prefix` | Begin van het pad |
| `resolver` | Id van de endpoint-builder. Bepaalt de werking van het endpoint en de HTTP-methode |
| `resolver_data.path` | Optioneel, wordt achter de `prefix` geplaatst |
| `resolver_data.*` | Aanvullende instellingen per resolver, die hieronder per resolver worden beschreven |

Het volledige pad is `prefix + path`. Placeholders die een resolver nodig heeft, zoals `{module_id}`, moeten in
het pad voorkomen.

Veelgebruikte `resolver_data`:

| Sleutel | Bij | Toelichting |
|---|---|---|
| `sort` | lijst-endpoints | `default: {column, order}` en `allowed_columns: [...]`. `order` is `asc` of `desc` |
| `allowed_roles` | `create_user`, `edit_user` | Welke rollen via de API mogen worden toegekend |
| `allowed_object_types` | `module_add_new_object`, `module_add_existing_object`, `list_all_latest_objects` | Toegestane objecttypen |
| `model_map`, `response_model_name` | `search`, `list_module_objects`, `list_all_latest_objects` | Modellen per type en de naam van het response-model |
| `search_columns` | `search` | Kolommen waarin wordt gezocht |
| `graph_iterations` | `object_graph` | Relaties die de graaf volgt |

### Resolvers in `main.yml`

| Groep | Resolvers |
|---|---|
| Inloggen | `auth_login_access_token`, `auth_reset_password` |
| Gebruikers | `list_users`, `search_users`, `create_user`, `get_user`, `edit_user`, `reset_user_password` |
| Modules | `create_module`, `list_modules`, `module_overview`, `edit_module`, `activate_module`, `complete_module`, `close_module`, `validate_module`, `module_list_statuses`, `module_patch_status`, `module_snapshot`, `module_add_new_object`, `module_add_existing_object`, `module_get_object_context`, `module_edit_object_context`, `module_remove_object`, `list_module_objects` |
| Publiek | `public_list_modules`, `public_module_overview` |
| Objecten | `object_counts`, `list_all_latest_objects` |
| Overig | `search`, `full_graph`, `object_graph`, `list_storage_files`, `storage_file_upload_file`, `detail_storage_file`, `download_storage_file`, `create_hoofdlijn`, `list_hoofdlijnen`, `search_hoofdlijn`, `detail_hoofdlijn`, `edit_hoofdlijn`, `delete_hoofdlijn` |
| Geo | `input_geo_latest_werkingsgebieden`, `input_geo_werkingsgebieden_history`, `input_geo_werkingsgebieden_detail`, `source_list_werkingsgebieden` (oud) |
| Publicaties | `*_publication_template(s)`, `*_publication_environment(s)`, `*_publication_act(s)`, `*_publication_area_of_jurisdictions`, `*_publication(s)`, `*_publication_version(s)`, `*_publication_version_attachment`, `*_publication_act_package(s)`, `*_publication_act_package_report(s)`, `*_publication_announcement(s)`, `*_publication_announcement_package(s)`, `*_publication_announcement_package_report(s)`, `list_unified_publication_packages`, `list_area_designation`, `list_thema`, `create_publication_version_pdf`, `create_announcement_pdf` |

De builder bij een id vind je door in `app/build/endpoint_builders/` te zoeken op `return "<resolver>"`. Daar
staat welke `resolver_data` de builder leest en welke placeholders verplicht zijn. Alle builders zijn geregistreerd
in `app/build/build_container.py`.

## `users_permissions`

Hier staan de rollen met hun permissies:

```yaml
users_permissions:
  "Behandelend Ambtenaar":
    - module_can_add_new_object_to_module
    - module_can_add_existing_object_to_module
    - module_can_edit_module_object_context
  "Basic": []
```

- De sleutel is de rolnaam. Diezelfde naam gebruik je bij `create-user` en in `allowed_roles`.
- De waarden zijn permissienamen uit `app/api/permissions.py`.
- Een nieuwe rol maak je aan door hier een sleutel toe te voegen.

Wat iedere rol mag, staat in [Gebruikers en rechten](gebruikers-en-rechten.md).

## `publication`

Hier staan de standaardwaarden voor drie onderdelen van een publicatie: de regeling, het besluit en de
kennisgeving. Ze werken als sjabloon. Maak je via de API een act, een publicatieversie of een kennisgeving aan, dan
kopieert de API het bijbehorende blok naar dat nieuwe record in de database. Vanaf dat moment pas je de waarden per
record aan via de API. Een wijziging in `main.yml` geldt dus alleen voor records die je na een herstart van de API
aanmaakt.

De meegeleverde waarden zijn die van Zuid-Holland. Pas ze aan voor je eigen organisatie voordat je gaat publiceren.

| Blok | Wordt in de publicatie | Gekopieerd bij | Later aanpassen met |
|---|---|---|---|
| [`act_defaults`](#act_defaults) | De regeling: de omgevingsvisie of het programma zelf | `POST /publication-acts` | `POST /publication-acts/{act_id}` |
| [`bill_defaults`](#bill_defaults) | Het besluit waarmee de regeling wordt vastgesteld of gewijzigd | `POST /publications/{publication_id}/version` | `POST /publication-versions/{version_id}` |
| [`announcement_defaults`](#announcement_defaults) | De kennisgeving, bijvoorbeeld van de terinzagelegging van een ontwerp | `POST /publication-act-packages/{act_package_id}/create-announcement` | `POST /publication-announcements/{announcement_id}` |

Ieder blok wordt bij het aanmaken ingelezen met een Pydantic-model uit
[`app/api/domains/publications/types/models.py`](../app/api/domains/publications/types/models.py). Dat model
bepaalt welke sleutels een blok kan hebben en wat de standaardwaarde is van een sleutel die je weglaat. Een sleutel
die het model niet kent, wordt genegeerd.

### `act_defaults`

De standaardwaarden voor de metadata van een nieuwe act, per documenttype (`omgevingsvisie` of `programma`). Bij
`POST /publication-acts` krijgt de act deze waarden als `meta_data` mee. Daarna pas je ze per act aan met
`POST /publication-acts/{act_id}`. Het inlezen gebeurt in
[`act_defaults_provider.py`](../app/api/domains/publications/services/act_defaults_provider.py).

```yaml
act_defaults:
  omgevingsvisie:
    meta_data:          # model: ActMetadata
      official_title: ""
      quote_title: ""
      subjects:
        - water
        - ruimtelijke_ordening
      jurisdictions:
        - omgevingsrecht
```

| Sleutel | Wordt in de regeling |
|---|---|
| `official_title` | De officiële titel |
| `quote_title` | De citeertitel |
| `subjects` | De onderwerpen, uit de STOP-waardelijst *onderwerp* |
| `jurisdictions` | De rechtsgebieden, uit de STOP-waardelijst *rechtsgebied* |

De titels zijn in de standaardwaarden leeg, omdat je ze per act invult. Hoe dat gaat, lees je in
[Publiceren inrichten](publicatie-inrichten.md#5-act).

### `bill_defaults`

De metadata en de teksten van het besluit, per procedure en documenttype, zoals `draft_omgevingsvisie` of
`final_programma`. De API kopieert `bill_metadata` en `bill_compact` naar de nieuwe publicatieversie. Dit gebeurt in
[`publication_version_defaults_provider.py`](../app/api/domains/publications/services/publication_version_defaults_provider.py).

```yaml
bill_defaults:
  draft_omgevingsvisie:
    bill_metadata:      # model: BillMetadata
      official_title: ""
      quote_title: ""
      subjects: [water, ruimtelijke_ordening]
      jurisdictions: [omgevingsrecht]
    bill_compact:       # model: BillCompact
      preamble: |
        <p>Vaststellingsbesluit Omgevingsvisie Provincie Zuid-Holland.</p>
      amendment_article: |
        De Omgevingsvisie wordt vastgesteld zoals gegeven in <IntRef ref="cmp_A">Bijlage A</IntRef> van dit Besluit.
      time_article: |
        <p>Deze Omgevingsvisie treedt in werking op [[EFFECTIVE_DATE]].</p>
      closing: |
        <p>Aldus vastgesteld in de vergadering van [[SIGNED_DATE]].</p>
      signed: |
        <p>Gedeputeerde Staten</p>
```

`bill_metadata` heeft dezelfde sleutels als `act_defaults`, maar dan voor het besluit. `bill_compact` bevat de
teksten van het besluit:

| Sleutel | Wordt in het besluit | Model |
|---|---|---|
| `preamble` | De aanhef | |
| `amendment_article` | Artikel I, dat zegt wat er wordt vastgesteld of gewijzigd | |
| `amendment_appendix` | Het nummer en opschrift van de bijlage met de wijzigingen. Standaard `A` en `bij Artikel I` | `AmendmentAppendix` |
| `custom_articles` | Extra artikelen in het besluit, elk met `number` en `content` | `Article` |
| `time_article` | Artikel II, over de inwerkingtreding | |
| `closing` | De slottekst | |
| `signed` | De ondertekening | |
| `appendices` | Bijlagen bij het besluit, elk met `number`, `title` en `content` | `Appendix` |
| `motivation` | De motivering, met `title`, `content` en eventueel eigen bijlagen | `Motivation` |

De omzetting naar het besluit in het publicatiepakket staat in `_get_besluit` in
[`dso_act_input_data_builder.py`](../app/api/domains/publications/services/act_package/dso_act_input_data_builder.py).

### `announcement_defaults`

De metadata en de teksten van de kennisgeving, met dezelfde sleutels per procedure en documenttype als
`bill_defaults`. De API kopieert `meta_data` en `contents` naar de nieuwe kennisgeving. Dit gebeurt in
[`publication_announcement_defaults_provider.py`](../app/api/domains/publications/services/publication_announcement_defaults_provider.py).

```yaml
announcement_defaults:
  draft_omgevingsvisie:
    meta_data:          # model: AnnouncementMetadata
      official_title: ""
      subjects: [water, ruimtelijke_ordening]
    contents:           # model: AnnouncementContent
      texts:
        - title: Ontwerp Omgevingsvisie Zuid-Holland
          description: |
            <p>Het ontwerp ligt ter inzage van [[BEGIN_INSPECTION_DATE]] tot en met [[END_INSPECTION_DATE]].</p>
```

| Sleutel | Wordt in de kennisgeving |
|---|---|
| `meta_data.official_title` | De officiële titel |
| `meta_data.subjects` | De onderwerpen |
| `contents.texts` | De tekstblokken, in deze volgorde. Een blok heeft een `title`, die als kop wordt getoond, en een `description` met de tekst in HTML (model `AnnouncementText`) |

De omzetting naar de kennisgeving staat in
[`dso_announcement_input_data_builder.py`](../app/api/domains/publications/services/announcement_package/dso_announcement_input_data_builder.py).

### Placeholders

In de teksten kun je placeholders gebruiken. Bij het maken van een pakket vervangt de API ze door een datum of link.

| Placeholder | Te gebruiken in | Wordt vervangen door |
|---|---|---|
| `[[ENACTMENT_DATE]]` | `amendment_article` | De datum van vaststelling (`procedural.enactment_date` van de publicatieversie) |
| `[[EFFECTIVE_DATE]]` | `time_article` | De datum van inwerkingtreding (`effective_date` van de publicatieversie) |
| `[[SIGNED_DATE]]` | `closing` | De datum van ondertekening (`procedural.signed_date` van de publicatieversie) |
| `[[BILL_URL]]` | `contents.texts[].description` | Een link naar het besluit op officielebekendmakingen.nl |
| `[[BEGIN_INSPECTION_DATE]]`, `[[END_INSPECTION_DATE]]` | `contents.texts[].description` | Het begin en einde van de terinzagelegging (`procedural` van de kennisgeving). Met `_SHORT` erachter, zoals `[[BEGIN_INSPECTION_DATE_SHORT]]`, krijg je een korte datumnotatie |

De sleutels van `bill_defaults` en `announcement_defaults` hebben de vorm `<procedure>_<documenttype>`, waarbij
`draft` voor ontwerp staat en `final` voor definitief.
