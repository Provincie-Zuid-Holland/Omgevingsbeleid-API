# Aan de slag

Dit document beschrijft hoe je de API lokaal installeert en start met een SQLite-database. Dat is de snelste
manier om te ontwikkelen. Werk je liever met PostgreSQL in Docker, raadpleeg dan
[Docker voor ontwikkeling](docker-ontwikkeling.md).

## Vereisten

- [uv](https://docs.astral.sh/uv/)
- SpatiaLite, de geografische uitbreiding voor SQLite
- Git

## 1. Code ophalen

```bash
git clone https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-API.git
cd Omgevingsbeleid-API
```

## 2. uv en SpatiaLite installeren

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
sudo apt install libsqlite3-mod-spatialite   # Debian/Ubuntu/Mint
```

Op macOS installeer je SpatiaLite met Homebrew: `brew install libspatialite`.

## 3. Dependencies installeren

```bash
uv sync
```

Dit commando maakt de virtuele omgeving `.venv/` aan en installeert alle pakketten uit `uv.lock`, inclusief de
ontwikkeltools.

Met het volgende commando kan je controleren of SpatiaLite correct wordt geladen:

```bash
uv run python -c "import sqlite3; c = sqlite3.connect(':memory:'); c.enable_load_extension(True); c.load_extension('mod_spatialite'); print(c.execute('select spatialite_version()').fetchone())"
```

## 4. Instellingen

```bash
cp .env.example .env
```

`.env.example` gaat uit van een PostgreSQL-database op `localhost`. Voor SQLite neem je in `.env` de volgende
waarden op:

```env
SQLALCHEMY_DATABASE_URI="sqlite+pysqlite:///api.db"
SECRET_KEY="een-lange-willekeurige-tekst-van-minstens-32-tekens"
```

Een ingevulde `SQLALCHEMY_DATABASE_URI` heeft altijd voorrang op de afzonderlijke `DB_*`-instellingen. Een volledig
overzicht van de instellingen staat in [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md).

## 5. Database aanmaken en vullen

```bash
make init-database    # maakt alle tabellen aan in api.db
make load-fixtures    # vult de database met voorbeelddata
```

Bij SQLite worden de tabellen rechtstreeks uit de SQLAlchemy-modellen aangemaakt. Migraties worden lokaal niet
gebruikt. Waarom dat zo is, lees je in [Database en migraties](database-en-migraties.md).

`load-fixtures` laadt de testdata uit `tests/fixtures/`, waaronder de onderstaande gebruikers. Het wachtwoord is
voor alle gebruikers `password`.

| E-mail | Rol |
|---|---|
| `admin@pzh.nl` | Superuser |
| `beheerder@pzh.nl` | Technisch Beheerder |
| `alice@pzh.nl` | Behandelend Ambtenaar |
| `viewer@pzh.nl` | Portefeuillehouder |

> Gebruik `load-fixtures` alleen voor ontwikkeling: de wachtwoorden van deze gebruikers zijn openbaar.

Een eigen gebruiker maak je aan met de CLI. De rollen en rechten staan beschreven in
[Gebruikers en rechten](gebruikers-en-rechten.md).

```bash
uv run python -m app.cmds create-user jij@example.nl "Jouw Naam" Superuser
```

## 6. Starten

```bash
make run
```

De API is daarna bereikbaar op `http://localhost:8000`:

| Adres | Omschrijving |
|---|---|
| `/docs` | Swagger UI, de interactieve API-documentatie |
| `/redoc` | ReDoc |
| `/health` | Status van de API en de databaseverbinding |

In Swagger log je in via de knop **Authorize**, met een e-mailadres en wachtwoord.

Om opnieuw te beginnen met een schone database:

```bash
make reset-test-database   # dropdb + initdb + load-fixtures
```

## Debuggen

- `make debug` start de API met debugpy op poort 8001, zodat je een IDE kunt koppelen.
- Voor VS Code zijn launch-configuraties beschikbaar in `.vscode/launch.json`. **API: Debug LAN exposed** start de
  API met de debugger. **API: Remote Debug** koppelt aan de debugger in de Docker-container (poort 5678).

## Veelgebruikte commando's

`make` zonder argumenten toont de volledige lijst. De belangrijkste zijn:

| Commando | Omschrijving |
|---|---|
| `make run` | API starten met automatisch herladen |
| `make test` | Voert alle tests uit. Uitleg staat in [Testen](testen.md) |
| `make check` | Lint- en formatcontrole, gelijk aan de controle in CI |
| `make fix` | Lintproblemen herstellen en code formatteren |
| `make reset-test-database` | Lokale database opnieuw opbouwen |

## Vervolg

- [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md) Alle instellingen uit `.env` en de omgeving, met hun standaardwaarden
- [Architectuur](architectuur.md) beschrijft de opbouw van de code.
- [Config: `main.yml`](config-main-yml.md) en [Config: objecten](config-objecten.md) beschrijven hoe je de API via
  configuratie inricht.
