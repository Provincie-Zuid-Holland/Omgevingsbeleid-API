# Configuratie per provincie

Een groot deel van de API staat niet in de code, maar in de YAML-bestanden in `config/`. Dit document legt uit
waarom dat zo is, wat je daardoor per provincie zelf bepaalt en wat (nog) vastligt. Hoe je de bestanden schrijft,
lees je in [Config: `main.yml`](config-main-yml.md) en [Config: objecten](config-objecten.md).

## Iedere provincie bouwt haar beleid anders op

De Omgevingswet schrijft voor welke instrumenten een provincie heeft, zoals de omgevingsvisie en het programma.
Hoe een provincie het beleid daarbinnen opbouwt, schrijft de wet niet voor. Zuid-Holland werkt met ambities,
beleidsdoelen, beleidskeuzes en maatregelen, die samen een keten vormen:

```
Ambitie → Beleidsdoel → Beleidskeuze → Maatregel
```

Een andere provincie kan meer of minder lagen hebben, andere namen gebruiken of andere velden willen vastleggen.
Als die opbouw in de code zou staan, zou iedere provincie de code moeten aanpassen en haar eigen versie moeten
bijhouden.

Daarom is de API in tweeën gesplitst:

- **De code** levert wat voor iedere provincie hetzelfde is: het versiebeheer van beleidsobjecten, modules en hun
  statussen, het publiceren naar het DSO, en gebruikers en rechten.
- **De configuratie** legt vast wat per provincie verschilt: welke objecttypen er zijn, hoe ze heten, welke velden
  ze hebben en hoe ze met elkaar samenhangen.

De namen van Zuid-Holland, zoals `ambitie`, `beleidskeuze` en `maatregel`, komen in de code dan ook niet voor.
Ze staan alleen in `config/`. Bij het opstarten maakt de API uit die bestanden de databasekolommen, de
Pydantic-modellen en de endpoints, zoals beschreven in [Architectuur](architectuur.md).

## Wat je per provincie bepaalt

| Onderwerp | Waar | Voorbeeld uit Zuid-Holland |
|---|---|---|
| De objecttypen en hun namen | [`objects/*.yml`](config-objecten.md) (`id`, `object_type`) | `ambitie`, `beleidsdoel`, `beleidskeuze`, `maatregel`, `gebiedsprogramma` |
| De velden en hun validatie | [`fields`](config-objecten.md#fields), [`models`](config-objecten.md#models), [`columns`](config-main-yml.md#columns) | Een beleidskeuze heeft `title`, `description`, `cause` en `provincial_interest`. De `roles` van een maatregel kies je uit een vaste lijst: *Presterende provincie*, *Responsieve provincie*, … |
| De samenhang tussen typen | `hierarchy_code` met de validator `object_code_allowed_type`, en de service `relations` | Ambitie → beleidsdoel → beleidskeuze → maatregel |
| De endpoints en hun paden | [`api`](config-objecten.md#api) | `/beleidskeuzes/valid`, `/beleidskeuzes/latest/{lineage_id}`, `/modules/{module_id}/object/beleidskeuze/{lineage_id}` |
| Wat ingevuld moet zijn bij vaststellen en publiceren | `<type>_module_validate` en [`validate_rules`](config-main-yml.md#validate_rules) | De titel van een beleidskeuze is 3 tot 200 tekens lang en `hierarchy_code` verwijst naar een beleidsdoel |
| De rollen en hun rechten | [`users_permissions`](config-main-yml.md#users_permissions) | *Behandelend Ambtenaar*, *Publiceerder*, *Portefeuillehouder* |
| De standaardwaarden van publicaties | [`publication`](config-main-yml.md#publication) | De onderwerpen `water`, `wonen` en `energie`, en de besluittekst *Dit programma treedt in werking op [[EFFECTIVE_DATE]].* |

## Drie soorten objecten

Niet ieder objecttype is even vrij in te richten. Er zijn op dit moment drie soorten:

| Soort | Voorbeelden in Zuid-Holland | Wat het is | Vrij in te richten |
|---|---|---|---|
| **Module-objecten** | `ambitie`, `beleidsdoel`, `beleidskeuze`, `maatregel` | De beleidsteksten van de provincie. Ze worden gewijzigd in een [module](modules.md) en gepubliceerd | Ja |
| **Atemporele objecten** | `nationaal_belang`, `wettelijke_taak`, `verplicht_programma` | Tekstobjecten zonder versies. Ze gaan niet door een module en worden niet gepubliceerd | Ja |
| **Annotatie-objecten** | `gebied`, `gebiedengroep`, `gebiedsaanwijzing`, `document` | Objecten die extra gegevens toevoegen aan beleidsobjecten, zoals een gebied of een PDF. Er is veel code speciaal voor deze typen geschreven. Daarom halen we ze waarschijnlijk uit de yml-bestanden, zodat duidelijk is dat de code ze zelf gebruikt | Nee |

## Wat vastligt

- **De annotatie-objecten.** De publicatie- en geocode zoekt deze typen op hun naam, bijvoorbeeld om gebieden en
  gebiedsaanwijzingen in het publicatiepakket op te nemen. Je kunt ze daarom niet hernoemen, en sommige velden zijn
  verplicht. Het doel is om deze typen op termijn uit de configuratie te halen, maar zover is het nog niet.
- **De documentsoorten** `omgevingsvisie` en `programma`. Dit zijn de instrumenten uit de Omgevingswet waarvoor
  de API publicaties maakt.
- **De basisvelden** die ieder object heeft, zoals `object_id`, `code`, `start_validity` en `end_validity`.
- **De werking** van versies, modules en publicaties.

## Een voorbeeld

> Dit voorbeeld is verzonnen.

Stel dat een provincie geen beleidskeuzes heeft, maar *opgaven* die direct onder een ambitie vallen. In plaats van
`beleidskeuze.yml` maakt zij een `opgave.yml`:

```yaml
id: opgave
object_type: opgave

api:
  routers:
    - prefix: /opgaven
      # ...

fields:
  hierarchy_code:
    name: hierarchy_code
    type: str
    column: hierarchy_code
  # ...

models:
  opgave_patch:
    fields:
      hierarchy_code:
        default: none
        optional: true
        validators:
          - id: object_code_allowed_type
            data:
              allowed_object_types:
                - ambitie
  # ...
```

Na het opstarten heeft de API endpoints als `/opgaven/valid`, krijgen objecten codes als `opgave-12` en kan een
opgave alleen onder een ambitie worden gehangen. Daarvoor is geen code gewijzigd. Het volledige stappenplan staat
in [Objecttype of veld toevoegen](objecttype-toevoegen.md#een-nieuw-objecttype-toevoegen).

Dat dit werkt, blijkt ook uit de tests: die draaien op een eigen configuratie in `tests/_config/`, met minder
objecttypen dan Zuid-Holland gebruikt.

## Huidige situatie

De map `config/` in dit project bevat de configuratie van Zuid-Holland. Hetzelfde geldt voor de
databasemigraties in `alembic/`. Beide staan nu nog in dit project.

De bedoeling is dat een provincie op termijn haar eigen configuratie en migraties beheert, en deze API gebruikt als
framework. Zover is het nog niet. Tot die tijd geldt voor een andere provincie:

- Verwijs met `MAIN_CONFIG_FILE` en `OBJECT_CONFIG_PATH` naar een eigen map met configuratie, zoals beschreven in
  [Een eigen configuratie gebruiken](objecttype-toevoegen.md#een-eigen-configuratie-gebruiken-andere-provincie).
- Iedere kolom die je toevoegt of wijzigt, vraagt om een eigen migratie. Hoe je die maakt, staat in
  [Database en migraties](database-en-migraties.md).
- Een frontend moet aansluiten op de objecttypen en endpoints uit je eigen configuratie.
