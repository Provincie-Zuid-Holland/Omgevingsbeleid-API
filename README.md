# Omgevingsbeleid API

<p align="center">
   <img src="https://avatars.githubusercontent.com/u/60095455?s=400&u=72f83477004260f0a11c119f40f27f30c6e4a12c&v=4" alt="Provincie Zuid-Holland" width="200">
</p>

De Omgevingsbeleid API is de backend waarmee de provincie haar omgevingsbeleid digitaal opstelt, beheert en
publiceert. Beleid wordt vastgelegd als afzonderlijke beleidsobjecten, zoals ambities, beleidsdoelen,
beleidskeuzes en maatregelen, die samen de omgevingsvisie en de programma's vormen. Wijzigingen in het beleid
bundel je in modules, die het besluitvormingsproces doorlopen en vervolgens gepubliceerd kunnen worden.

De API is ontwikkeld door de **Provincie Zuid-Holland** en wordt als open source software beschikbaar gesteld
onder de European Union Public Licence (EUPL) v1.2. Andere provincies, overheden en organisaties kunnen de software
vrij gebruiken, aanpassen en doorontwikkelen.

## Functionaliteit

- **Beheer van beleidsobjecten.** Van ieder beleidsobject wordt de volledige versiegeschiedenis vastgelegd,
  inclusief geldigheidsperiode.
- **Modules.** Samenhangende beleidswijzigingen worden voorbereid in een module. Een module doorloopt de
  statussen van het besluitvormingsproces en wordt na vaststelling in zijn geheel het geldende beleid.
- **Publicatie.** Op basis van een module worden publicatiepakketten (STOP/TPOD) samengesteld voor aanlevering aan
  de Landelijke Voorziening Bekendmaken en Beschikbaarstellen (LVBB) en het Digitaal Stelsel Omgevingswet (DSO).
  Via de services van KOOP kunnen PDF-voorvertoningen worden gegenereerd.
- **Geografische gegevens.** Werkingsgebieden en gebiedsaanwijzingen worden gekoppeld aan beleidsobjecten.
- **Configureerbaar.** Iedere provincie bouwt haar beleid anders op en gebruikt eigen termen. Daarom staan de
  objecttypen, velden en endpoints niet in de code, maar in YAML-configuratie in `config/`. De meegeleverde
  configuratie is die van Zuid-Holland; wat een provincie zelf bepaalt en wat vastligt, staat in
  [Configuratie per provincie](docs/configuratie-per-provincie.md).

## Techniek

De API is geschreven in Python met FastAPI en SQLAlchemy. In productie wordt PostgreSQL met PostGIS
gebruikt. Voor lokale ontwikkeling en de geautomatiseerde tests wordt SQLite met SpatiaLite gebruikt.

## Installatie

Met de volgende stappen draai je de API lokaal met een SQLite-database. De volledige uitleg, inclusief de
vereisten, staat in [Aan de slag](docs/aan-de-slag.md).

```bash
uv sync
cp .env.example .env    # stel SQLALCHEMY_DATABASE_URI in op "sqlite+pysqlite:///api.db"
make init-database
make load-fixtures
make run                # API-documentatie op http://localhost:8000/docs
```

Voor het hosten van de API, zie [Docker voor productie](docs/docker-productie.md).

## Documentatie

De documentatie staat in [`docs/`](docs/README.md).

| Onderwerp | Document |
|---|---|
| Lokale ontwikkelomgeving | [Aan de slag](docs/aan-de-slag.md) |
| Instellingen en omgevingsvariabelen | [Omgevingsvariabelen](docs/configuratie-omgevingsvariabelen.md) |
| Ontwikkelen met Docker | [Docker voor ontwikkeling](docs/docker-ontwikkeling.md) |
| Hosting | [Docker voor productie](docs/docker-productie.md) |
| Database en migraties | [Database en migraties](docs/database-en-migraties.md) |
| Gebruikers, rollen en authenticatie | [Gebruikers en rechten](docs/gebruikers-en-rechten.md) |
| Beheercommando's | [CLI-commando's](docs/cli-commandos.md) |
| Opbouw van de applicatie | [Architectuur](docs/architectuur.md), [Domeinen](docs/domeinen.md) |
| Functionele onderdelen | [Modules](docs/modules.md), [Publicaties](docs/publicaties.md), [Geo en werkingsgebieden](docs/geo-werkingsgebieden.md) |
| Configuratie | [Configuratie per provincie](docs/configuratie-per-provincie.md), [`main.yml`](docs/config-main-yml.md), [`objects/*.yml`](docs/config-objecten.md), [Objecttype of veld toevoegen](docs/objecttype-toevoegen.md) |
| Testen en kwaliteitsborging | [Testen](docs/testen.md), [Kwaliteit en CI](docs/kwaliteit-en-ci.md) |

## Bijdragen

Bijdragen zijn welkom. Lees eerst [CONTRIBUTING.md](CONTRIBUTING.md) voor de werkwijze. Vragen en meldingen kun je
indienen via [GitHub Issues](https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-API/issues). Meld
beveiligingsproblemen niet via Issues; hoe dat wel moet, staat in [CONTRIBUTING.md](CONTRIBUTING.md#beveiliging).

## Licentie

Uitgebracht onder de European Union Public Licence (EUPL) v1.2; zie [LICENSE.md](LICENSE.md). De bijdragers zijn vermeld in [AUTHORS](AUTHORS).
