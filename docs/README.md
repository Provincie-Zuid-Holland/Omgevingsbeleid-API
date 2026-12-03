# Documentatie Omgevingsbeleid API

Deze documentatie beschrijft hoe je de Omgevingsbeleid API installeert, host, configureert en uitbreidt.

## De API in gebruik nemen

Wil je de API gebruiken voor je eigen provincie of organisatie, dan doorloop je meestal deze stappen:

1. **Begrijpen hoe de API is in te richten.** In [Configuratie per provincie](configuratie-per-provincie.md) lees
   je wat je zelf bepaalt, zoals je objecttypen en hun namen, en wat vastligt.
2. **De API lokaal draaien.** [Aan de slag](aan-de-slag.md) beschrijft hoe je de API met testdata op je eigen
   computer start, zodat je kunt zien hoe alles werkt.
3. **Gebruikers en rechten instellen.** In [Gebruikers en rechten](gebruikers-en-rechten.md) maak je de eerste
   gebruikers aan en bepaal je welke rol wat mag.
4. **Publiceren inrichten.** Lees eerst [Publicaties](publicaties.md) en zet daarna je environments, ambtsgebied,
   templates en acts op met [Publiceren inrichten](publicatie-inrichten.md).
5. **De API hosten.** [Docker voor productie](docker-productie.md),
   [Database en migraties](database-en-migraties.md) en [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md)
   beschrijven wat je nodig hebt voor een eigen server.

## Alle documenten

### Installatie en hosting

| Document | Onderwerp |
|---|---|
| [Aan de slag](aan-de-slag.md) | Lokale installatie met SQLite: uv, SpatiaLite, database en testdata |
| [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md) | Alle instellingen uit `.env` en de omgeving, met hun standaardwaarden |
| [Docker voor ontwikkeling](docker-ontwikkeling.md) | De API met PostgreSQL in Docker, met debugger en automatisch herladen |
| [Docker voor productie](docker-productie.md) | Voorbeeldbestanden voor het zelf hosten van de API |
| [Database en migraties](database-en-migraties.md) | Een PostgreSQL-database inrichten, bijwerken en migraties maken |
| [Gebruikers en rechten](gebruikers-en-rechten.md) | De eerste gebruikers, rollen, permissies en authenticatie |
| [CLI-commando's](cli-commandos.md) | De beheercommando's van `python -m app.cmds` |

### Werking

| Document | Onderwerp |
|---|---|
| [Architectuur](architectuur.md) | Opbouw van de code, het opstartproces, dependency injection en events |
| [Domeinen](domeinen.md) | De domeinen in `app/api/domains/` en het versiebeheer van beleidsobjecten |
| [Modules](modules.md) | Het redactieproces: wijzigingen voorbereiden, statussen doorlopen en afronden |
| [Publicaties](publicaties.md) | Van module tot publicatiepakket voor het DSO |
| [Publiceren inrichten](publicatie-inrichten.md) | Environments, ambtsgebied, templates en acts opzetten |
| [Geo en werkingsgebieden](geo-werkingsgebieden.md) | Werkingsgebieden, gebieden en gebiedsaanwijzingen |

### Configuratie (`config/`)

| Document | Onderwerp |
|---|---|
| [Configuratie per provincie](configuratie-per-provincie.md) | Waarom de API uit configuratie wordt opgebouwd, wat iedere provincie zelf bepaalt en wat vastligt |
| [Config: `main.yml`](config-main-yml.md) | Kolommen, validatieregels, algemene endpoints, rollen en standaardwaarden voor publicaties |
| [Config: `objects/*.yml`](config-objecten.md) | Objecttypen: velden, modellen, validators, services en endpoints |
| [Objecttype of veld toevoegen](objecttype-toevoegen.md) | Stappenplan, inclusief de databasemigratie |

### Ontwikkeling

| Document | Onderwerp |
|---|---|
| [Testen](testen.md) | Opzet van de testomgeving, testdata en conventies |
| [Kwaliteit en CI](kwaliteit-en-ci.md) | Ruff, GitHub Actions en dependencybeheer met uv |

De werkwijze voor het aanleveren van wijzigingen staat in [CONTRIBUTING.md](../CONTRIBUTING.md).
