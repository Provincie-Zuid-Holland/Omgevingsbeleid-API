# CLI-commando's

De API heeft een command line interface in `app/cmds.py`, gebouwd met [Click](https://click.palletsprojects.com/).
Bij het starten van de CLI wordt de volledige configuratie ingelezen, net als bij de API zelf. De
[omgevingsvariabelen](configuratie-omgevingsvariabelen.md) gelden daarom ook voor de CLI.

```bash
uv run python -m app.cmds --help                      # lokaal
docker compose exec api python -m app.cmds --help     # Docker voor ontwikkeling
```

| Commando | Omschrijving | Make-target |
|---|---|---|
| `initdb` | Alle tabellen aanmaken op basis van de modellen, zonder migraties | `make init-database` |
| `dropdb` | Alle tabellen verwijderen | `make drop-database` |
| `load-fixtures` | Testdata laden | `make load-fixtures` |
| `create-user` | Gebruiker aanmaken | — |
| `check-images` | Afbeeldingen controleren op AVG-risico's | — |
| `check-pdfs` | PDF-bestanden controleren op metadata | — |

## `initdb` en `dropdb`

```bash
uv run python -m app.cmds initdb
uv run python -m app.cmds dropdb
```

- `initdb` maakt alle tabellen in één keer aan (`create_all`). Dit is bedoeld voor SQLite en lokale ontwikkeling.
  Voor PostgreSQL op een server worden migraties gebruikt, zoals beschreven in
  [Database en migraties](database-en-migraties.md).
- Beide commando's weigeren te draaien wanneer `DB_PASS` niet gelijk is aan `Passw0rd`, `password` of
  `omgevingsbeleid`. Deze controle voorkomt dat ze per ongeluk op een echte database worden uitgevoerd. Voor
  `load-fixtures` geldt dezelfde controle.

## `load-fixtures`

```bash
uv run python -m app.cmds load-fixtures
```

Dit commando laadt de testdata uit `tests/fixtures/data/`: gebruikers, objecten, modules en publicaties. Het gaat
om dezelfde data die de tests gebruiken. Alle gebruikers hebben het wachtwoord `password`. Met welke gebruiker je
inlogt, staat in [Aan de slag](aan-de-slag.md#5-database-aanmaken-en-vullen).

Net als `initdb` en `dropdb` weigert dit commando te draaien als `DB_PASS` geen bekend ontwikkelwachtwoord is.
Gebruik het alleen op een lege ontwikkeldatabase.

## `create-user`

```bash
uv run python -m app.cmds create-user EMAIL NAAM ROL [ROL ...] [--password WACHTWOORD]
```

Zonder `--password` vraagt het commando tweemaal om het wachtwoord. De regels en achtergrond staan in
[Gebruikers en rechten](gebruikers-en-rechten.md).

## `check-images` en `check-pdfs` (AVG)

```bash
uv run python -m app.cmds check-images
uv run python -m app.cmds check-pdfs
```

Deze commando's sporen bestanden op die persoonsgegevens kunnen bevatten. Ze wijzigen **niets** en rapporteren
alleen via de log.

- `check-images` controleert alle afbeeldingen in de tabel `assets`. Het commando meldt afbeeldingen met
  EXIF-gegevens (zoals GPS-locatie of cameragegevens), met een onverwacht formaat (anders dan PNG of JPEG) of die
  niet te openen zijn. Per afbeelding wordt vermeld in welke objecten en moduleobjecten deze wordt gebruikt.
- `check-pdfs` controleert geüploade PDF-bestanden (`storage_files`) en publicatiebestanden
  (`publication_storage_files`) op niet-toegestane metadata, zoals auteur of gebruikte software. Ook hier wordt
  vermeld waar het bestand wordt gebruikt.
