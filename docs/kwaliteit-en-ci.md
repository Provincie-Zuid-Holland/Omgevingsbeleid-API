# Kwaliteit en CI

## Linting en formattering

De code wordt gecontroleerd en geformatteerd met [Ruff](https://docs.astral.sh/ruff/). De instellingen staan in
`pyproject.toml`.

```bash
make check     # alleen controleren, zoals in CI
make fix       # problemen herstellen en formatteren
make format    # alleen formatteren
```

## GitHub Actions

Bij een pull request naar `main` worden de volgende workflows uit `.github/workflows/` uitgevoerd:

| Workflow | Controle |
|---|---|
| `tests.yml` | Alle tests, met coverage. Het resultaat staat in de samenvatting van de job |
| `ruff.yml` | `make check` |
| `alembic-heads.yml` | Controleert dat er precies één Alembic-head is |
| `validate-pr-title.yml` | De titel van de pull request begint met `feat:`, `fix:`, `docs:`, `style:`, `refactor:`, `test:` of `chore:`, gevolgd door een spatie |

Pull requests worden samengevoegd met *squash merge*, waarbij de titel de commitboodschap wordt. Daarom moet de
titel het juiste voorvoegsel hebben.

## Dependencies beheren met uv

De dependencies staan in `pyproject.toml`, de exacte versies in `uv.lock`. Commit deze twee bestanden altijd samen.

```bash
uv add <pakket>                       # runtime-dependency toevoegen
uv add --dev <pakket>                 # alleen voor ontwikkeling (tests, linting)
uv remove <pakket>                    # dependency verwijderen
uv lock --upgrade                     # alles bijwerken binnen de toegestane versies
uv lock --upgrade-package <pakket>    # één pakket bijwerken
uv sync                               # .venv gelijktrekken met uv.lock
uv tree                               # afhankelijkheden tonen
```

- Pas `uv.lock` niet met de hand aan en installeer niets met `pip install` in de virtuele omgeving.
- Voer na het wisselen van branch `uv sync` uit. Een verouderde virtuele omgeving herken je aan importfouten.
- Een andere Python-versie stel je in met `uv python pin 3.14`, gevolgd door `uv sync`.
- De DSO-bibliotheek (`dso`) is een git-dependency uit
  [Omgevingsbeleid-DSO](https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-DSO), vastgezet op een tag in
  `[tool.uv.sources]`. Voor een nieuwe versie pas je die tag aan en voer je `uv lock` uit.
