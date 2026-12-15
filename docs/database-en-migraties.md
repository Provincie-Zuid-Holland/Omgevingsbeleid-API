# Database en migraties

Op een server draait de API op PostgreSQL met PostGIS, en het schema bouw je op met Alembic-migraties. Voor
lokale ontwikkeling is SQLite genoeg. Daar wordt het schema rechtstreeks uit de modellen opgebouwd, dus zijn er geen
migraties nodig. Hoe je dat opzet, lees je in [Aan de slag](aan-de-slag.md).

## Een nieuwe database inrichten

1. Maak een lege PostgreSQL-database aan en zet daarin PostGIS aan, net als in de Docker-opstellingen:
   ```sql
   CREATE DATABASE omgevingsbeleid;
   \c omgevingsbeleid
   CREATE EXTENSION postgis;
   ```
   De image `postgis/postgis` doet dit al voor de database in `POSTGRES_DB`.
2. Geef de API de verbindingsgegevens, als losse `DB_*`-variabelen of als één `SQLALCHEMY_DATABASE_URI`. Welke
   variabelen er zijn, staat in [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md).
3. Bouw het schema op:
   ```bash
   uv run alembic upgrade head
   ```
4. Maak de eerste gebruiker aan:
   ```bash
   uv run python -m app.cmds create-user beheer@provincie.nl "Naam Beheerder" "Technisch Beheerder"
   ```
   Het commando vraagt daarna om een wachtwoord. Welke rollen er zijn, lees je in
   [Gebruikers en rechten](gebruikers-en-rechten.md).

Gebruik op PostgreSQL nooit `initdb`. Dat commando maakt de tabellen aan zonder Alembic bij te werken, waarna
geen enkele migratie meer slaagt. Is het toch gebeurd, volg dan
[De eerste migratie faalt op bestaande tabellen](#de-eerste-migratie-faalt-op-bestaande-tabellen).

## Bijwerken naar een nieuwe versie

Een nieuwe versie van de API kan migraties bevatten. Voer die uit voordat je de nieuwe versie start:

1. Maak een back-up van de database, bijvoorbeeld met `pg_dump`.
2. Bekijk eventueel eerst welke SQL er wordt uitgevoerd met `uv run alembic upgrade head --sql`.
3. Voer de migraties uit met `uv run alembic upgrade head`.
4. Start de nieuwe versie van de API.

Met `uv run alembic current` zie je op welke migratie de database nu staat.

| Situatie | Commando | Wat het doet |
|---|---|---|
| PostgreSQL op je eigen machine | `uv run alembic upgrade head` | Voert de openstaande migraties uit. Zet `DB_HOST=localhost`, want de standaardwaarde is `postgres` |
| Docker voor ontwikkeling | `make docker-alembic-do-upgrade` | Voert de migraties uit in de API-container. `make docker-init` doet dit ook |
| Productievoorbeeld | `make prod-migrate` | Bouwt de image en voert de migraties uit in een eenmalige container. Hoe die opzet werkt, staat in [Docker voor productie](docker-productie.md) |

## Een migratie maken

Iedere wijziging aan het schema vraagt om een migratie, ook een nieuwe kolom die je in `config/main.yml` toevoegt.
Lokaal met SQLite merk je dat niet, omdat `initdb` de tabellen uit de modellen opbouwt. Een wijziging is pas klaar
als de migratie er is.

1. Zorg dat je PostgreSQL-database op de laatste versie staat (`alembic upgrade head`).
2. Pas de modellen in `app/core/tables/` aan, of de kolommen onder `columns:` in `config/main.yml`.
3. Laat Alembic een migratie genereren:
   ```bash
   uv run alembic revision --autogenerate -m "veld toelichting toevoegen"
   ```
   In Docker gebruik je `make docker-alembic-create-revision`. Dat geeft geen `-m` mee, dus hernoem het bestand
   daarna zelf.
4. Controleer de migratie en vul haar aan. Autogenerate ziet niet alles. Let vooral op de volgende punten.
   - Een kolom uit `config/main.yml` hoort op `objects` én `module_objects`. Een kolom met `static: true` hoort
     op `object_statics`.
   - Bestaande data omzetten doet Alembic niet. Schrijf die datamigratie zelf.
   - Namen van constraints volgen `app/core/db/metadata.py`, bijvoorbeeld `fk_objects_created_by_id_users` voor
     de foreign key van `objects.created_by_id` naar `users`.
   - Schrijf een `downgrade()` die de wijziging echt terugdraait.
5. Test de migratie op PostgreSQL: `alembic upgrade head`, `alembic downgrade -1` en opnieuw `alembic upgrade head`.


## Problemen oplossen

### De eerste migratie faalt op bestaande tabellen

Er is `initdb` gebruikt op deze database. De tabellen bestaan dan al, maar de tabel `alembic_version` niet, dus
Alembic begint bij de eerste migratie. Komt het schema overeen met de laatste migratie, markeer de database dan als
bijgewerkt:

```bash
uv run alembic stamp head
```

Weet je niet zeker of het schema overeenkomt, begin dan met een lege database en voer `alembic upgrade head` uit.

### Na `dropdb` maakt `alembic upgrade head` niets aan

`dropdb` verwijdert de tabellen van de API, maar niet `alembic_version`. Alembic denkt daarom dat de database al
bijgewerkt is. Begin daarom met een lege database. In Docker doe je dat met `make docker-restart`.

### Twee heads in Alembic

Als twee branches allebei een migratie toevoegen, ontstaan er twee heads. De GitHub-workflow `alembic-heads.yml`
laat een pull request naar `main` dan falen. Rebase op `main`, zoek de huidige head op met `uv run alembic heads` en
laat `down_revision` van je eigen migratie daarnaar verwijzen.

### Alembic geeft een fout met een SQLite-URL

Alembic werkt alleen met PostgreSQL. Een SQLite-database bouw je op met `initdb`, zoals beschreven in
[Lokale database opnieuw opbouwen](#lokale-database-opnieuw-opbouwen).

### `initdb` of `dropdb` weigert te draaien

`initdb`, `dropdb` en `load-fixtures` draaien alleen als `DB_PASS` een van de bekende ontwikkelwachtwoorden is
(`Passw0rd`, `password` of `omgevingsbeleid`). Zo voer je ze niet per ongeluk uit op een echte database. Met SQLite
laat je `DB_PASS` op de standaardwaarde staan.

## Lokale database opnieuw opbouwen

Met SQLite bouw je de database zo opnieuw op:

```bash
make drop-database     # verwijdert alle tabellen
make init-database     # maakt alle tabellen opnieuw aan uit de modellen
make load-fixtures     # laadt de testdata
```

`make reset-test-database` voert deze drie stappen achter elkaar uit.


### Postgres extensies

Op dit moment worden de volgende PostgreSQL extensies gebruikt:
- `age`: Apache AGE maakt van Postgres een graafdatabase
- `pg_trgm`: doet fuzzy tekstzoeken op basis van trigrammen
- `pgcrypto`: levert cryptografische functies in SQL: hashing, wachtwoordhashing, encryptie en willekeurige bytes