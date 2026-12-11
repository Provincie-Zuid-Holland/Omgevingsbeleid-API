# Modules

Een **module** is een samenhangende set wijzigingen in het beleid die gezamenlijk door de besluitvorming gaat.
Binnen een module voeg je objecten toe, wijzig je ze of beëindig je ze. Het geldende beleid in `objects` verandert
pas wanneer de module wordt afgerond. De code staat in `app/api/domains/modules/`, de tabellen in
`app/core/tables/modules.py`.

## Van wijziging tot geldend beleid

In `objects` staat het huidige beleid. Wil je dat veranderen, dan maak je een module, bijvoorbeeld
"Herziening 2026":

1. Je voegt de objecten toe die je wilt wijzigen of beëindigen, of je maakt nieuwe objecten aan, en past ze aan.
   `objects` blijft in die tijd ongewijzigd.
2. De module doorloopt de statussen tot en met `Vastgesteld`.
3. Je publiceert de inhoud van de module naar het landelijke systeem, eerst als ontwerp en later als definitieve
   versie. Pas met de geslaagde definitieve publicatie is het nieuwe beleid juridisch geldend. Hoe dat werkt, lees
   je in [Publicaties](publicaties.md).
4. Daarna rond je de module af. De moduleobjecten worden naar `objects` gekopieerd, zodat `objects` weer
   overeenkomt met het gepubliceerde beleid.

## Statussen

Een module doorloopt de volgende statussen, in deze volgorde:

1. `Ontwerp GS Concept`
2. `Ontwerp GS`
3. `Ontwerp PS`
4. `Ter Inzage`
5. `Definitief ontwerp GS Concept`
6. `Definitief ontwerp GS`
7. `Definitief ontwerp PS`
8. `Vastgesteld`

Daarnaast zijn er drie interne statussen:

| Status | Betekenis |
|---|---|
| `Niet-Actief` | Aangemaakt, maar nog niet geactiveerd |
| `Gesloten` | Afgebroken |
| `Module afgerond` | Afgerond. De wijzigingen zijn opgenomen in `objects` |

De statussen zonder "Concept" zijn **openbaar**. Moduleobjecten in een openbare status zijn zonder inloggen
beschikbaar via `/revisions/...` en worden meegenomen in de zoekfunctie.

Een module heeft geen eigen statuskolom. De huidige status is de laatste rij in `module_status_history`, zodat de
volledige geschiedenis bewaard blijft.

## Levensloop

| Stap | Endpoint | Toelichting |
|---|---|---|
| Aanmaken | `POST /modules` | De module krijgt de status `Niet-Actief` en er worden modulemanagers aangewezen |
| Activeren | `POST /modules/{module_id}/activate` | De status wordt `Ontwerp GS Concept` |
| Objecten toevoegen | `POST /modules/{module_id}/add-new-object` en `/add-existing-object` | Een nieuw object, of een bestaand object dat wordt gewijzigd of beëindigd |
| Objecten bewerken | `PATCH /modules/{module_id}/object/<type>/{lineage_id}` | Iedere wijziging levert een nieuwe conceptversie op in `module_objects` |
| Context bewerken | `POST /modules/{module_id}/object-context/{object_type}/{lineage_id}` | De reden waarom het object in de module zit, en de actie |
| Object verwijderen | `DELETE /modules/{module_id}/remove/{object_type}/{lineage_id}` | |
| Valideren | `GET /modules/{module_id}/validate` | Voert de validatieregels uit die onder [Validatie](#validatie) staan |
| Status wijzigen | `PATCH /modules/{module_id}/status` | Alleen als de module **vergrendeld** is |
| Afronden | `POST /modules/{module_id}/complete` | Alleen bij status `Vastgesteld` en als de module vergrendeld is |
| Sluiten | `POST /modules/{module_id}/close` | Afbreken zonder het beleid te wijzigen |

## Vergrendelen

Een module heeft een vlag `temporary_locked`, die je instelt via `POST /modules/{module_id}` (bewerken):

- **Niet vergrendeld**: objecten kunnen worden toegevoegd en bewerkt, maar de status kan niet veranderen.
- **Vergrendeld**: de inhoud ligt vast, en de status kan worden gewijzigd of de module kan worden afgerond.

Zo verandert de inhoud niet terwijl een status wordt vastgelegd. Omdat iedere conceptversie bewaard blijft, kun je
achteraf opvragen hoe de module eruitzag op het moment van een bepaalde status:
`GET /modules/{module_id}/snapshot/{status_id}`.

## Acties: Create, Edit en Terminate

Bij ieder object in een module hoort een actie, vastgelegd in `module_object_context`:

| Actie | Betekenis |
|---|---|
| `Create` | Nieuw object. Er komt een nieuwe rij in `object_statics` met de code `<type>-<nummer>` |
| `Edit` | Wijziging van een bestaand object |
| `Terminate` | Het object vervalt en krijgt bij het afronden een `end_validity` |

## Validatie

`GET /modules/{module_id}/validate` controleert de inhoud aan de hand van regels die je instelt in
`config/main.yml` onder `validate_rules.module`, zoals verplichte velden per objecttype, verboden HTML en het
bestaan van het bovenliggende object. Welke regels er zijn en hoe je ze instelt, staat in
[Config: `main.yml`](config-main-yml.md#validate_rules).

Een module kan alleen de status `Vastgesteld` krijgen als de validatie slaagt. Iedere melding heeft een `severity`.
Alleen meldingen met `error` laten de validatie mislukken. Meldingen met `warning` of `info` staan wel in de lijst,
maar de `status` blijft dan `OK`.

## Afronden

Afronden werkt `objects` bij met wat er gepubliceerd is. Rond een module daarom pas af als de definitieve publicatie
is geslaagd.

Bij `complete` gebeurt het volgende:

1. Ieder moduleobject wordt een nieuwe rij in `objects`, met `adjust_on` verwijzend naar de moduleversie. De vorige
   versies blijven in `objects` staan als historie.
2. `start_validity` wordt de datum uit het verzoek, of anders het huidige moment. Geef hier de
   inwerkingtredingsdatum uit de publicatie mee.
3. Bij `Terminate` wordt `end_validity` gelijk aan `start_validity`, zodat het object vanaf die datum niet meer
   door de `/valid`-endpoints wordt teruggegeven.
4. De module krijgt de status `Module afgerond` en wordt gesloten.

Vanaf `start_validity` geven de `/valid`-endpoints de nieuwe versies terug.

## Publicaties

Een module vormt ook de basis voor een publicatie: je publiceert de inhoud van een module in een bepaalde status.
Dat gebeurt vóór het afronden, zoals beschreven in [Publicaties](publicaties.md).
