# Docker voor productie

> **Dit zijn voorbeeldbestanden.** Ze laten zien hoe je de API met PostgreSQL/PostGIS kunt hosten en zijn getest
> als werkend startpunt, maar ze zijn **niet** afgestemd op jouw omgeving. Controleer ze en pas ze aan voordat je
> ze in productie gebruikt, met aandacht voor secrets, TLS en reverse proxy, back-ups, monitoring, resources,
> netwerk en updates van de images. Je blijft zelf verantwoordelijk voor een veilige installatie.

## De bestanden

| Bestand | Omschrijving |
|---|---|
| `docker/production/Dockerfile` | Image in twee fasen. In de eerste fase installeert uv de dependencies (zonder ontwikkeltools) in een virtuele omgeving. De tweede fase is een kleine `python:3.13-slim`-image met alleen die omgeving en de code. De container draait als gebruiker `app` (niet als root), zonder `--reload` en zonder debugger, en heeft een `HEALTHCHECK` op `/health` |
| `docker-compose.production.yml` | De API met `postgis/postgis:18-3.7`, als Compose-project `omgevingsbeleid-production` (los van de ontwikkelopzet). De database heeft geen openbare poort en de API luistert alleen op `127.0.0.1:8000` |
| `.env.production.example` | Voorbeeld van de instellingen. Kopieer dit naar `.env.production` en vul daar je eigen waarden in |

## Starten

```bash
cp .env.production.example .env.production
# Vul ten minste SECRET_KEY (minstens 32 tekens) en DB_PASS in, en pas de overige waarden aan waar nodig.

make prod-migrate
make prod-up
```

`make prod-migrate` bouwt de image, start de database en voert in een losse, tijdelijke container de migraties uit.
Op een lege database bouwt dat het volledige schema op. Daarna start `make prod-up` de API en wacht tot database en
API gezond zijn.

Met het volgende commando controleer je of de API draait:

```bash
curl http://127.0.0.1:8000/health
# {"status":"healthy","database":"ok",...}
```

## Eerste gebruiker

Een nieuwe database bevat nog geen gebruikers. De eerste beheerder maak je aan met de CLI:

```bash
make prod-create-user args='beheer@jouw-organisatie.nl "Naam Beheerder" "Technisch Beheerder"'
```

Meer over rollen staat in [Gebruikers en rechten](gebruikers-en-rechten.md).

## Make-commando's

| Commando | Omschrijving |
|---|---|
| `make prod-build` | Bouwt de image vanuit `docker/production/Dockerfile`, zonder iets te starten |
| `make prod-up` | Bouwt de image waar nodig, start database en API op de achtergrond en wacht tot beide healthy zijn |
| `make prod-down` | Stopt en verwijdert de containers. Het volume `postgres-data` **blijft bestaan** |
| `make prod-logs` | Toont de logs van alle services en blijft ze volgen (`logs -f`) |
| `make prod-migrate` | Bouwt de image en voert `alembic upgrade head` uit in een container die daarna weer wordt verwijderd (`run --rm`) |
| `make prod-create-user args='<e-mail> "<naam>" <rol>'` | Maakt een gebruiker aan via `app.cmds create-user` in de draaiende API-container |

Alle commando's gebruiken `docker compose -f docker-compose.production.yml --env-file .env.production`.
