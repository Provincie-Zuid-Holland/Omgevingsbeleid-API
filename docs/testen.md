# Testen

## Tests uitvoeren

```bash
make test                     # alle tests
make testx                    # uitgebreide uitvoer, stopt bij de eerste fout
make testcase case=latest     # alleen tests waarvan de naam "latest" bevat
make testcov                  # met coverage (coverage.xml)
```

Voor de tests is SpatiaLite nodig. Hoe je dat installeert, staat in
[Aan de slag](aan-de-slag.md#2-uv-en-spatialite-installeren). Een database of `.env` is niet nodig, want de tests
gebruiken hun eigen instellingen. Die staan in `pyproject.toml` onder `[tool.pytest.ini_options] env`.

## Opbouw

- De tests staan in `tests/`, in dezelfde mappenstructuur als `app/`. De test voor
  `app/api/domains/objects/endpoints/object_latest_endpoint.py` staat bijvoorbeeld in
  `tests/app/api/domains/objects/endpoints/object_latest_endpoint_test.py`.
- Testbestanden eindigen op `_test.py`.
- De tests gebruiken een eigen, beperktere configuratie in `tests/_config/main.yml` en `tests/_config/objects/`,
  zodat ze niet afhankelijk zijn van de productieconfiguratie.

## De testomgeving

`tests/conftest.py` regelt het volgende:

| Onderdeel | Werking |
|---|---|
| Database | SQLite in het geheugen (aiosqlite), met SpatiaLite en foreign keys ingeschakeld. Het schema wordt eenmalig opgebouwd uit de modellen |
| Testdata | Wordt eenmaal per testrun geladen uit `tests/fixtures/data/` |
| Isolatie | Iedere test draait in een transactie die na afloop wordt teruggedraaid. Wijzigingen van een test, ook via een endpoint dat `commit()` aanroept, zijn dus niet zichtbaar voor de volgende test |
| Tijd | De klok staat vast op **2026-01-01** (freezegun). De testdata ligt in 2025, zodat die vanuit de tests gezien al geldig is |
| Async | Alle tests zijn `async def` (anyio). Een gewone `def`-test geeft een fout |
| HTTP | `httpx2.AsyncClient` rechtstreeks op de applicatie, zonder echte server |

De volgende fixtures zijn in tests beschikbaar:

| Fixture | Omschrijving |
|---|---|
| `client` | HTTP-client zonder login |
| `admin`, `beheerder`, `ambtenaar`, `viewer`, `owner_1`, `owner_3`, `manager_of_module_4` | HTTP-client, ingelogd als de betreffende testgebruiker |
| `session` | De `AsyncSession` van de test |
| `ctx` | Context met onder meer de testdata (`ctx.f`) |

## Een test schrijven

```python
import httpx2
import pytest

from tests.conftest import Context
from tests.fixtures.internal.spec.objects import BeleidskeuzeSpec, MaatregelSpec
from tests.fixtures.internal.types import Ref


@pytest.mark.parametrize(
    "prefix, ref",
    [
        pytest.param("/beleidskeuzes", Ref(BeleidskeuzeSpec, "beleidskeuze_1_latest_valid"), id="beleidskeuze-1"),
        pytest.param("/maatregelen", Ref(MaatregelSpec, "maatregel_1_latest_valid"), id="maatregel-1"),
    ],
)
async def test_object_latest_returns_most_recent_version(client: httpx2.AsyncClient, ctx: Context, prefix: str, ref: Ref):
    expected = ctx.f.find(ref).spec

    response = await client.get(f"{prefix}/latest/{expected.object_id}")
    assert response.status_code == 200, response.text
    assert response.json()["id"] == str(expected.id)
```

Bij het schrijven van tests gelden de volgende afspraken:

- **Vergelijk met de testdata, niet met vaste waarden.** Geef een fixture een `key=` en zoek die op met
  `ctx.f.find(Ref(SpecType, key)).spec`. Heb je alleen het id nodig, gebruik dan
  `ctx.f.primary_key_uuid(Ref(SpecType, key))`. Vaste titels, datums of aantallen gaan stuk zodra er testdata
  bijkomt.
- **Parametriseer** in plaats van bijna identieke tests te kopiëren, en zet de cases direct in
  `@pytest.mark.parametrize` boven de test.
- Gedeelde fixtures, zoals ingelogde clients, horen in `tests/conftest.py`.
- Test tijdgevoelige code met de vastgezette klok, niet met de werkelijke datum.

## Testdata (fixtures)

De testdata staat in `tests/fixtures/data/`, in Python-bestanden die op volgorde worden geladen:

| Bestanden | Inhoud |
|---|---|
| `d001`–`d049` | Gebruikers, assets, bestanden, geografische brongegevens en areas |
| `d050`–`d199` | Objecten in 2025, bestanden, hoofdlijnen en relaties |
| `d201`–`d299` | Modules in verschillende statussen |
| `d301`–`d399` | Publicatietemplates, omgevingen, acts, publicaties en pakketten |

De data wordt beschreven met *specs* (`tests/fixtures/internal/spec/`). Vaste velden worden automatisch aangevuld
(Prefill), verwijzingen met `Ref(...)` worden opgelost (Linker) en daarna wordt alles opgeslagen (Persist). De
objecten en status van een module beschrijf je binnen `with col.in_module(id)`.

Met `make load-fixtures` laad je dezelfde data in je lokale database.

De laadpijplijn staat in `tests/fixtures/internal/`, de specs per type in `tests/fixtures/internal/spec/`.
