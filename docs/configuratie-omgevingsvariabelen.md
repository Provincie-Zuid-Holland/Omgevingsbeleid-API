# Omgevingsvariabelen

De API leest zijn instellingen in de klasse `Settings` (`app/core/settings.py`), met behulp van
[pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/).

## Hoe instellingen worden gelezen

- Instellingen komen uit **omgevingsvariabelen** en uit een **`.env`-bestand** in de map waarin je de API start.
  Een omgevingsvariabele heeft voorrang op dezelfde waarde in `.env`.
- Geneste instellingen schrijf je met `__`, bijvoorbeeld `PUBLICATION_KOOP__PRE__API_KEY`.

Gebruik `.env.example` en `.env.production.example` enkel als startpunt.

## Beveiliging

| Variabele | Standaard | Toelichting |
|---|---|---|
| `SECRET_KEY` | `secret-key-which-is-at-least-32-bytes-long` | Sleutel waarmee de JWT-tokens worden ondertekend (HS256). **Stel in productie altijd een eigen, willekeurige waarde van minstens 32 tekens in.** Met de standaardwaarde kan iedereen geldige tokens maken. Een sleutel genereer je met `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `240` | Hoe lang een token na het inloggen geldig blijft, in minuten |

## Database

De database kun je op twee manieren instellen:

1. **Met één URL** in `SQLALCHEMY_DATABASE_URI`. Is deze ingevuld, dan worden de `DB_*`-waarden genegeerd.
2. **Met losse onderdelen** via `DB_*`. Als `SQLALCHEMY_DATABASE_URI` leeg is, stelt de API de URL daaruit samen.
   De Docker-opstellingen werken op deze manier.

| Variabele | Standaard | Toelichting |
|---|---|---|
| `SQLALCHEMY_DATABASE_URI` | leeg (dan samengesteld uit `DB_*`) | Volledige SQLAlchemy-URL, bijvoorbeeld `postgresql+psycopg://gebruiker:wachtwoord@localhost:5432/omgevingsbeleid` of `sqlite+pysqlite:///api.db` |
| `DB_DIALECT` | `postgresql+psycopg` | Dialect en driver |
| `DB_HOST` | `postgres` | Host van de database. De standaardwaarde is de naam van de databaseservice in Docker Compose. Draai je de API buiten Docker |
| `DB_PORT` | `5432` | Poort |
| `DB_NAME` | `omgevingsbeleid` | Naam van de database |
| `DB_USER` | `omgevingsbeleid` | Gebruiker |
| `DB_PASS` | `omgevingsbeleid` | Wachtwoord. Wordt ook gebruikt als beveiliging voor `initdb` en `dropdb`, zoals beschreven in [CLI-commando's](cli-commandos.md) |
| `SQLALCHEMY_ECHO` | `False` | Met `True` worden alle SQL-queries gelogd, wat nuttig is bij het debuggen |

Alleen `postgresql` en `sqlite` worden ondersteund.

## Configuratiebestanden

| Variabele | Standaard | Toelichting |
|---|---|---|
| `MAIN_CONFIG_FILE` | `./config/main.yml` | Hoofdconfiguratie, beschreven in [Config: `main.yml`](config-main-yml.md) |
| `OBJECT_CONFIG_PATH` | `./config/objects/` | Map met de objecttypen, beschreven in [Config: objecten](config-objecten.md) |

De paden zijn relatief ten opzichte van de map waarin je de API start. 

## Publicaties en KOOP

| Variabele | Standaard | Toelichting |
|---|---|---|
| `PUBLICATION_KOOP__<CODE>__API_KEY` | geen | API-sleutel voor de KOOP-services van publicatieomgeving `<CODE>` |
| `PUBLICATION_KOOP__<CODE>__RENVOOI_API_URL` | geen | URL van de renvooiservice (wijzigingsmarkeringen) |
| `PUBLICATION_KOOP__<CODE>__PREVIEW_API_URL` | geen | URL van de besluitpreviewservice (PDF-voorbeelden) |
| `PUBLICATION_OW_DATASET` | `provincie Zuid-holland` | Dataset-aanduiding in de OW-bestanden. **Pas deze aan voor je eigen organisatie** |
| `PUBLICATION_OW_GEBIED` | `provincie Zuid-holland` | Gebiedsaanduiding in de OW-bestanden. **Pas deze aan voor je eigen organisatie** |
| `PUBLICATION_PDF_EXPORT_TIMEOUT_SECONDS` | `300` | Time-out per verzoek aan de PDF-previewservice |

`<CODE>` is de `code` die je opgeeft bij het aanmaken van de publicatieomgeving, zoals
beschreven in [Publiceren inrichten](publicatie-inrichten.md#1-environment). De code is hoofdlettergevoelig.
Voor een omgeving met de code `PRE` ziet dat er zo uit:

```env
PUBLICATION_KOOP__PRE__API_KEY="..."
PUBLICATION_KOOP__PRE__RENVOOI_API_URL="https://renvooiservice-eto.overheid.nl"
PUBLICATION_KOOP__PRE__PREVIEW_API_URL="https://besluitpreviewservice-eto.overheid.nl"
```

Geef voor elke publicatieomgeving alle drie de waarden op. Meer over het publicatieproces lees je in [Publicaties](publicaties.md).

## OpenAPI-weergave

| Variabele | Standaard | Toelichting |
|---|---|---|
| `PROJECT_NAME` | `Omgevingsbeleid API` | Titel in `/docs` |
| `PROJECT_DESC` | korte omschrijving | Omschrijving in `/docs` |
| `OPENAPI_LOGO` | logo van de Provincie Zuid-Holland | Logo in de OpenAPI-specificatie (`x-logo`) |

## Logging (alleen als omgevingsvariabele)

Deze variabelen worden met `os.getenv` gelezen (`app/core/logging.py`) en dus **niet** uit `.env`. Stel ze in als
echte omgevingsvariabele, bijvoorbeeld in Docker Compose, in je shell of op je hostingplatform.

| Variabele | Standaard | Toelichting |
|---|---|---|
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` of `ERROR` |
| `LOG_LOGGER_NAME` | `obzh` | Naam van de applicatielogger |
| `API_ENV` | `unknown environment` | Naam van de omgeving. Wordt als `api_env` aan iedere logregel toegevoegd |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | leeg | Als deze is ingevuld, gaan logs en traces naar Azure Monitor / Application Insights |
| `AZURE_LOGGING_LEVEL` | `30` (warning) | Logniveau voor de Azure-bibliotheken, als getal |

## Uvicorn (productievoorbeeld)

`WEB_CONCURRENCY` wordt door [uvicorn](https://www.uvicorn.org/settings/) zelf gelezen en bepaalt het aantal
workerprocessen in de [productieopzet met Docker](docker-productie.md).
