# Gebruikers en rechten

## De eerste gebruiker aanmaken

Een nieuwe database bevat geen gebruikers. De eerste gebruiker maak je aan met de CLI:

```bash
uv run python -m app.cmds create-user EMAIL NAAM ROL [ROL ...] [--password WACHTWOORD]
```

Enkele voorbeelden:

```bash
# Het commando vraagt tweemaal om het wachtwoord
uv run python -m app.cmds create-user beheer@example.nl "Beheer Account" Superuser

# Meerdere rollen; zet rollen met een spatie tussen aanhalingstekens
uv run python -m app.cmds create-user jan@example.nl "Jan Jansen" "Technisch Beheerder" "Regisseur Omgevingsbeleid"
```

**Waarom via de CLI?** Via de API (`POST /users`) kunnen alleen de rollen uit `allowed_roles` in
`config/main.yml` worden toegekend. Superuser en Technisch Beheerder staan daar niet tussen, dus gebruikers met
die rollen maak je altijd met de CLI aan.

## Rollen

De rollen en hun permissies staan in `config/main.yml` onder `users_permissions`. Er is geen aparte lijst in
Python: wat in de configuratie staat, is wat er bestaat.

| Rol | Rechten |
|---|---|
| `Superuser` | Alles |
| `Technisch Beheerder` | Alles |
| `Regisseur Omgevingsbeleid` | Modules en objecten beheren, gebruikers aanmaken en een deel van de publicatiefuncties |
| `Publiceerder` | Publicaties, pakketten, omgevingen en templates, en bestanden uploaden |
| `Behandelend Ambtenaar` | Objecten aan modules toevoegen en de bijbehorende context bewerken |
| `Ambtelijk opdrachtgever` | Alleen de eigenaren van een object wijzigen (`can_patch_object_static`) |
| `Portefeuillehouder` | Geen extra permissies (alleen lezen) |
| `Basic` | Geen extra permissies (alleen lezen) |

De exacte lijst staat in `config/main.yml`. Rollen pas je aan of voeg je toe in de configuratie, zoals beschreven in
[Config: `main.yml`](config-main-yml.md#users_permissions).

## Hoe permissies werken

- Een permissie is een tekst, zoals `module_can_create_module`. Alle permissies die de code controleert, staan in
  `app/api/permissions.py`.
- Een gebruiker heeft een permissie als ten minste één van zijn rollen die permissie heeft.
- Een endpoint controleert dit met `PermissionService.guard_valid_user` (`app/api/services/permission_service.py`).
- Sommige endpoints geven daarnaast toegang op basis van eigenaarschap. Een modulemanager of eigenaar van een
  object mag dan een actie uitvoeren, ook als zijn rol de permissie niet heeft.

> Een verkeerd gespelde permissie in de configuratie geeft geen foutmelding. De rol krijgt dan stilletjes een
> permissie die nergens wordt gecontroleerd, en mist de permissie die je bedoelde. Neem de namen daarom over uit
> `app/api/permissions.py`.

## Inloggen

De API gebruikt de OAuth2-"password flow" met JWT-tokens.

```bash
curl -X POST http://localhost:8000/login/access-token \
  -d "username=beheer@example.nl" -d "password=..."
```

De API antwoordt met een token:

```json
{"access_token": "eyJ...", "token_type": "bearer", "identifier": "..."}
```

Stuur het token vervolgens met ieder verzoek mee:

```
Authorization: Bearer eyJ...
```

- Het token wordt ondertekend met `SECRET_KEY` (HS256) en blijft `ACCESS_TOKEN_EXPIRE_MINUTES` minuten geldig
  (standaard 240).
- Wachtwoorden worden opgeslagen met Argon2.
- In Swagger (`/docs`) log je in via de knop **Authorize**.

## Gebruikers beheren via de API

| Endpoint | Omschrijving |
|---|---|
| `GET /users`, `GET /users/search` | Gebruikers opvragen en zoeken |
| `POST /users` | Gebruiker aanmaken (alleen met rollen uit `allowed_roles`) |
| `GET /users/{user_uuid}`, `POST /users/{user_uuid}` | Gebruiker bekijken en bewerken |
| `POST /users/{user_uuid}/reset-password` | Maakt een nieuw, willekeurig wachtwoord voor een gebruiker aan |
| `POST /password-reset` | Je eigen wachtwoord wijzigen |
