# Architectuur

Dit document beschrijft de opbouw van de code en wat er gebeurt wanneer de API opstart. Het uitgangspunt van het
ontwerp is dat een groot deel van de API wordt gegenereerd uit configuratie. De YAML-bestanden in `config/`
bepalen welke objecttypen, databasekolommen, Pydantic-modellen en endpoints er bestaan. Daardoor kan iedere
provincie de API afstemmen op de eigen beleidsstructuur en termen, zoals beschreven in
[Configuratie per provincie](configuratie-per-provincie.md).

## Mappenstructuur

```
app/
├── main.py            # ASGI-applicatie, startpunt voor uvicorn (app.main:app)
├── cmds.py            # CLI: python -m app.cmds
├── build/             # Opbouw bij het opstarten: YAML → tabellen, modellen, routes
│   ├── api_builder.py
│   ├── build_container.py      # DI-container voor de opbouw
│   ├── fastapi_builder.py      # FastAPI-applicatie, exception handlers, /health
│   ├── endpoint_builders/      # één builder per resolver-id
│   ├── events/                 # build-events (uitbreiden van kolommen en modellen)
│   ├── objects/                # basisvelden en -kolommen van ieder object
│   └── services/               # config-parser, tabellen- en modellenbouwers, validators
├── api/               # Alles wat tijdens requests wordt uitgevoerd
│   ├── api_container.py        # DI-container voor de API
│   ├── domains/                # objects, modules, publications, users, werkingsgebieden, others
│   ├── events/                 # API-events en listeners (onder meer verrijking van responses)
│   ├── services/               # algemene services (permissies, gebruikers, asynchrone validators)
│   ├── permissions.py          # alle permissienamen
│   └── dependencies.py         # FastAPI-dependencies
├── core/              # Functionaliteit dat zowel door build/ als api/ wordt gebruikt
│   ├── settings.py
│   ├── logging.py
│   ├── db/                     # engine, sessies, naamgevingsconventie, mixins
│   ├── tables/                 # SQLAlchemy-tabellen
│   └── services/               # MainConfig, ModelsProvider
└── commands/          # implementatie van de CLI-commando's
config/                # main.yml en objects/*.yml
alembic/               # migraties (PostgreSQL)
tests/                 # tests en testdata
```

## Het opstartproces

Bij het importeren van `app.main` wordt de volledige API opgebouwd.

1. **`BuildContainer`** wordt aangemaakt, met alle builders, listeners en validators die voor de opbouw nodig zijn.
2. **`ApiBuilder.build()`** voert de volgende stappen uit:
   1. `ConfigParser` leest `config/main.yml` en alle bestanden in `config/objects/`.
   2. `TablesBuilder` voegt de kolommen uit `main.yml` toe aan de tabellen `objects`, `module_objects` en
      `object_statics`. In `app/core/tables/` bevatten deze tabellen daarom alleen de structurele kolommen.
   3. `ObjectModelsBuilder` maakt voor ieder model uit de objectconfiguratie een Pydantic-model en registreert dat
      in de `ModelsProvider`.
   4. Voor ieder endpoint in de configuratie zoekt de `ApiBuilder` de endpoint-builder die bij de `resolver`-id
      hoort, en maakt daarmee een route.
3. **`ApiContainer`** wordt aangemaakt: de DI-container met repositories, services en event-listeners.
4. **`FastAPIBuilder`** maakt de FastAPI-applicatie aan, voegt de routes toe, stelt de OpenAPI-specificatie en de
   exception handlers in en registreert `/health`.

## Dependency injection

De code gebruikt [dependency-injector](https://python-dependency-injector.ets-labs.org/). Een handler heeft de
volgende vorm:

```python
@inject
async def view_object_latest_endpoint(
    lineage_id: int,
    object_repository: Annotated[ObjectRepository, Depends(Provide[ApiContainer.object_repository])],
    session: Annotated[AsyncSession, Depends(depends_db_session)],
    context: Annotated[ObjectLatestEndpointContext, Depends()],
) -> BaseModel:
    ...
```

- Services en repositories worden uit de `ApiContainer` gehaald met `Depends(Provide[ApiContainer.x])`.
- De databasesessie komt uit `depends_db_session`. Ieder request krijgt één sessie binnen een transactie, die
  wordt **gecommit** als het request slaagt en **teruggedraaid** bij een exceptie.
- `context` bevat de gegevens die de builder uit de configuratie heeft afgeleid, zoals het objecttype en het
  response-model. Dit is een manier om informatie uit de yaml aan het endpoint te geven.

Nieuwe services en repositories registreer je in `app/api/api_container.py`.

## Events

De applicatie kent twee eventsystemen met dezelfde werking: een listener geeft met zijn generieke type aan op welk
event hij reageert, en kan het event aanpassen of vervangen.

**Build-events** (`app/build/events/`) worden tijdens het opstarten verwerkt:

| Event | Doel |
|---|---|
| `GenerateTableEvent` | Kolomtypen die een foreign key of relatie vereisen, zoals `user_uuid` en `object_code` |
| `CreateModelEvent` | Velden toevoegen aan een Pydantic-model op basis van de `services:` in de configuratie |

Deze listeners worden geregistreerd in `BuildContainer` (`app/build/build_container.py`).

**API-events** (`app/api/events/`) worden tijdens een request verwerkt:

| Event | Moment |
|---|---|
| `BeforeSelectExecutionEvent` | Voordat objecten worden opgehaald, bijvoorbeeld om relaties mee te laden |
| `RetrievedObjectsEvent` | Na het ophalen van objecten, om de response te verrijken |
| `RetrievedModuleObjectsEvent` | Idem, voor moduleobjecten |
| `ModuleObjectPatchedEvent` | Na het wijzigen van een moduleobject, bijvoorbeeld om afbeeldingen op te slaan of een gebied te verwerken |

Deze listeners worden geregistreerd in `ApiContainer.event_listeners`. Een listener is alleen actief voor modellen
waarvan de `services:`-configuratie de bijbehorende sleutel bevat. Zo bepaal je per model welke verwerking
plaatsvindt. Welke services er zijn en hoe je
ze instelt, staat in [Config: objecten](config-objecten.md#services).

## Logging

De logging wordt ingesteld in `app/core/logging.py`. Gebruik `log_message(...)`, dat de omgeving (`API_ENV`) en
het request aan iedere logregel toevoegt. Is `APPLICATIONINSIGHTS_CONNECTION_STRING` ingesteld, dan worden logs
ook naar Azure Monitor gestuurd. De bijbehorende instellingen staan in
[Omgevingsvariabelen](configuratie-omgevingsvariabelen.md#logging-alleen-als-omgevingsvariabele).
