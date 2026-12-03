# Objecttype of veld toevoegen

Dit document beschrijft stap voor stap de twee meest voorkomende configuratiewijzigingen. De betekenis van alle
sleutels staat in [Config: `main.yml`](config-main-yml.md) en [Config: objecten](config-objecten.md).

Werk altijd vanuit een bestaand voorbeeld: kopieer een type dat lijkt op wat je nodig hebt en pas het aan.

## Een veld toevoegen aan een bestaand type

Als voorbeeld krijgt `maatregel` een veld `toelichting_kort`.

**1. Kolom in `config/main.yml`.** Als er al een geschikte kolom bestaat, bijvoorbeeld omdat een ander type die
gebruikt, kun je deze stap overslaan.

```yaml
columns:
  toelichting_kort:
    name: toelichting_kort
    type: str
    nullable: true      # nodig, want standaard is een kolom NOT NULL
```

Hoort het veld bij het object als geheel en niet bij een versie (zoals eigenaren), voeg dan `static: true` toe.

**2. Veld in `config/objects/maatregel.yml`:**

```yaml
fields:
  toelichting_kort:
    name: toelichting_kort      # gelijk aan de kolomnaam
    type: str
    column: toelichting_kort
    validators:
      - id: none_to_default_value
```

**3. Veld in de juiste modellen.** Meestal zijn dat `_full` (detail), `_patch` (wijzigen) en `_module_validate`
(als het veld verplicht wordt), en soms ook `_basic` en `_extended`:

```yaml
models:
  maatregel_full:
    fields:
      toelichting_kort:
  maatregel_patch:
    fields:
      toelichting_kort:
        default: none
        optional: true
        validators:
          - id: plain_text
          - id: length
            data: {min: 0, max: 500}
```

Moet er op het veld gefilterd of gesorteerd kunnen worden, voeg het dan toe aan `allowed_filter_columns` of `sort`
in `api`.

**4. Validatie (indien nodig).** Moet een HTML-veld door de modulevalidatie worden gecontroleerd, voeg het dan toe
aan de `fields` van de betreffende regels onder `validate_rules` in `main.yml`, bijvoorbeeld `forbidden_html_tags`.

**5. Migratie.** Lokaal werkt het veld nu al, maar op PostgreSQL bestaat de kolom nog niet:

```bash
uv run alembic revision --autogenerate -m "maatregel toelichting kort"
```

Controleer dat de kolom wordt toegevoegd aan **`objects` én `module_objects`**, of aan `object_statics` bij
`static: true`. Hoe je de migratie maakt, lees je in
[Database en migraties](database-en-migraties.md#een-migratie-maken).

**6. Controleren.** Start de API (`make run`) en controleer in `/docs` of het veld in de juiste endpoints staat.
Voer daarna `make test` uit.

## Een nieuw objecttype toevoegen

Als voorbeeld komt er een type `opgave`.

**1. Kies een voorbeeld en kopieer het.**

- Voor een type dat via modules wordt beheerd: kopieer `config/objects/beleidsregel.yml` (eenvoudig) of
  `maatregel.yml` (uitgebreid).
- Voor een type dat direct wordt beheerd: kopieer `nationaal_belang.yml` (atemporeel).

```bash
cp config/objects/beleidsregel.yml config/objects/opgave.yml
```

**2. Pas het bestand aan.**

- Verander `id` en `object_type` in `opgave`.
- Laat alle model-ids beginnen met `opgave_` en de modelnamen met `Opgave`. Model-ids moeten uniek zijn over alle
  bestanden, dus een gekopieerd id botst met het origineel.
- Pas de paden in `api` aan, zoals `/opgaven`, `/opgave/static/...` en `/modules/{module_id}/object/opgave`.
- Richt de velden en relaties in zoals het nieuwe type ze nodig heeft.

**3. Nieuwe kolommen** voeg je toe aan `main.yml` als het type velden heeft die nog niet bestaan, zoals hierboven beschreven.
Behoud de standaardvelden `title`, `description`, `hierarchy_code` en de eigenaren, omdat de code daarvan uitgaat.

**4. Registreer het type in `config/main.yml`.** Deze stap wordt gemakkelijk vergeten, en dan gaat het zonder
foutmelding mis:

| Plaats | Reden |
|---|---|
| `model_map` | Zoeken en lijsten met alle typen |
| `api` → `module_add_new_object` → `allowed_object_types` | Nieuwe objecten van dit type in modules |
| `api` → `module_add_existing_object` → `allowed_object_types` | Bestaande objecten wijzigen in modules |
| `api` → `list_all_latest_objects` → `allowed_object_types` | `GET /objects/valid` |
| `validate_rules.module.required_object_fields` | Modulevalidatie (`opgave: opgave_module_validate`) |
| `validate_rules.publication.required_object_fields.<documenttype>` | Als het type wordt gepubliceerd |
| `validate_rules.*.hoofdlijnen_check.allowed_object_types` | Als het type hoofdlijnen heeft |
| `api` → `object_graph` → `graph_iterations` | Als het type in de relatiegraaf moet verschijnen |

**5. Relaties met andere typen.** Moet `opgave` bijvoorbeeld aan `beleidskeuze` gekoppeld kunnen worden, pas dan
bij beide typen dezelfde drie plekken aan.

- Voeg het andere type toe aan `overwrite_relations.allowed_object_types_relations`.
- Voeg het toe aan de `relations`-service in de `_full`-modellen, zodat de relaties in de response staan.
- Pas zo nodig de validators `object_code_allowed_type` aan, anders wordt een code van het andere type geweigerd.

**6. Migratie.** Voor het type zelf is **geen** migratie nodig, omdat alle typen de tabellen `objects`,
`module_objects` en `object_statics` delen. Alleen nieuwe kolommen vragen om een migratie.

**7. Publiceren.** Moet het type in een omgevingsvisie of programma terechtkomen, pas dan ook de publicatietemplate
aan. Die staat in de database, zoals beschreven in [Publicaties](publicaties.md#templates).

**8. Controleren.**

- Start de API met `make run`. Fouten in model-ids en resolvers worden direct bij het opstarten gemeld.
- Controleer in `/docs` of de tag `opgave` alle verwachte endpoints bevat.
- Maak in een module een `opgave` aan, wijzig die, valideer de module en rond het af.
- Voer `make test` uit.

## Een eigen configuratie gebruiken (andere provincie)

De configuratie is bedoeld om per organisatie aan te passen. De achtergrond, en wat er vastligt, staat in
[Configuratie per provincie](configuratie-per-provincie.md). De annotatie-objecten (`gebied`, `gebiedengroep`,
`gebiedsaanwijzing` en `document`) kun je niet hernoemen, omdat de code ze op hun naam zoekt. Je kunt de
bestanden in `config/` wijzigen, of met `MAIN_CONFIG_FILE` en `OBJECT_CONFIG_PATH` naar een eigen map verwijzen.
Pas in dat geval ook de onderdelen aan die naar Zuid-Holland verwijzen.

- `publication.*_defaults` in `main.yml` bevat de titels, onderwerpen en het ambtsgebied van Zuid-Holland.
- `PUBLICATION_OW_DATASET` en `PUBLICATION_OW_GEBIED` stel je in op je eigen organisatie, zoals beschreven bij
  [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md#publicaties-en-koop).
- De publicatietemplates in de database moeten passen bij je eigen objecttypen.

Iedere wijziging die kolommen toevoegt of verandert, vraagt om een migratie.
