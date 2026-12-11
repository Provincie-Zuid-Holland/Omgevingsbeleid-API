# Docker voor ontwikkeling

Met `docker-compose.yml` draai je de API samen met PostgreSQL/PostGIS. Deze opzet is **alleen bedoeld voor
ontwikkeling**: de API herstart bij iedere wijziging en er draait
altijd een debugger. Hoe je de API host, lees je in [Docker voor productie](docker-productie.md).

## Services

| Service | Image | Poorten | Omschrijving |
|---|---|---|---|
| `api` | `docker/api/Dockerfile` | `8000` → API, `5678` → debugpy | Python 3.13 met alle dependencies in `/opt/venv`. De repository wordt gemount op `/code`. Supervisor start `debugpy` met `uvicorn --reload` |
| `postgres` | `docker/postgres/Dockerfile` | `5432` | PostgreSQL 18 met PostGIS 3.6 en de extensies `age`, `pg_trgm` en `pgcrypto` (`docker/postgres/01-extensions.sql`) |

De API-container krijgt de databasegegevens via de `DB_*`-variabelen in `docker-compose.yml`: host `postgres`, en
`omgevingsbeleid` als gebruiker, wachtwoord en databasenaam.

> **Let op:** omdat de hele repository wordt gemount, leest de API in de container ook je `.env`. Staat daarin een
> `SQLALCHEMY_DATABASE_URI`, dan heeft die voorrang op de `DB_*`-waarden uit Compose en maakt de container
> verbinding met een andere database. Gebruik voor Docker daarom de `DB_*`-variabelen, of laat
> `SQLALCHEMY_DATABASE_URI` weg.

## Starten

```bash
make docker-init
```

Dit commando bouwt de images, start de services, wacht tot ze gezond zijn en voert daarna de migraties uit
(`alembic upgrade head`). De API-documentatie staat vervolgens op `http://localhost:8000/docs`.

Testdata laden en een gebruiker aanmaken:

```bash
make docker-load-fixtures
docker compose exec api python -m app.cmds create-user jij@example.nl "Jouw Naam" "Technisch Beheerder"
```

## Make-commando's

| Commando | Omschrijving |
|---|---|
| `make docker-init` | Start de services zoals `docker-up` en bouwt daarna het schema op met `alembic upgrade head` |
| `make docker-up` | Bouwt de images waar nodig, start de services en wacht tot ze healthy zijn. Migraties worden niet uitgevoerd |
| `make docker-down` | Stopt en verwijdert de containers, en verwijdert **ook het databasevolume** |
| `make docker-restart` | Voert `docker-down` en daarna `docker-init` uit, zodat je met een lege, gemigreerde database begint |
| `make docker-api` | Opent een bash-shell in de API-container |
| `make docker-psql` | Opent `psql` op de database `omgevingsbeleid` in de postgres-container |
| `make docker-load-fixtures` | Laadt de testdata uit `tests/fixtures/` in de Docker-database. Het schema moet al bestaan |
| `make docker-create-tables-no-migrations` | Maakt de tabellen aan uit de modellen (`initdb`) zonder `alembic_version` bij te werken. Een latere `alembic upgrade head` faalt dan op tabellen die al bestaan |
| `make docker-drop-database` | Verwijdert de tabellen (`dropdb`), maar laat `alembic_version` staan. Een latere `alembic upgrade head` denkt dan dat alles al bestaat en maakt niets aan. Wil je opnieuw beginnen, gebruik dan `docker-restart` |
| `make docker-alembic-create-revision` | Genereert een nieuwe migratie met `--autogenerate` op basis van het verschil tussen de modellen en de database. Er wordt geen `-m` meegegeven |
| `make docker-alembic-show-upgrade` | Toont de SQL van de openstaande migraties zonder die uit te voeren |
| `make docker-alembic-do-upgrade` | Voert de openstaande migraties uit tot de laatste versie (`head`) |

Gebruik in Docker de migraties (`make docker-init`).
Wil je daarna een schone database, gebruik dan `make docker-restart`. Meer over de database migraties lees je in [Database en migraties](database-en-migraties.md).

## Debuggen

debugpy luistert in de container op poort 5678. Start in VS Code de configuratie **API: Remote Debug**. Die maakt
verbinding met `localhost:5678` en koppelt `/code` aan je werkmap, zodat breakpoints in je eigen bestanden werken.

## Problemen oplossen

- **De API-container herstart steeds.** Bekijk de logs met `docker compose logs -f api`. Vaak zit er een fout in
  `config/*.yml`, omdat de volledige configuratie bij het opstarten wordt ingelezen.
- **Poort 5432 of 8000 is al in gebruik.** Stop de lokale PostgreSQL of API, of pas de poorten aan in
  `docker-compose.yml`.
- **De database is leeg of beschadigd.** Met `make docker-restart` begin je volledig opnieuw.
