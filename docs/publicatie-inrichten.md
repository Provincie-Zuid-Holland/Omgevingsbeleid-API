# Publiceren inrichten

Voordat je vanuit een module kunt publiceren, heeft de database gegevens nodig die specifiek zijn voor jouw
provincie. Dat zijn **environments**, een **ambtsgebied**, en per documenttype dat je publiceert (`omgevingsvisie`,
`programma`) een **template** en per environment een **act**. Dit document beschrijft hoe je de initiele gegevens instelt. Hoe je daarna een
publicatie maakt, staat in [Publicaties](publicaties.md#werkwijze).

Templates beheer je in de frontend
([Omgevingsbeleid-Frontend](https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-Frontend)). Voor environments,
het ambtsgebied en acts heeft de frontend nog geen schermen. Die maak je aan in de Swagger UI van de API, de interactieve
API-documentatie op `/docs`. Hoe dat werkt, staat in [Werken in de Swagger UI](#werken-in-de-swagger-ui).

| Stap | Waar | Afhankelijk van |
|---|---|---|
| 1. Environment | Swagger UI, `POST /publication-environments` | - |
| 2. KOOP-instellingen | Omgevingsvariabelen van de API | De `code` van de environment |
| 3. Ambtsgebied | Swagger UI, `POST /publication-aoj` | - |
| 4. Template, per documenttype | Frontend, **Publicatietemplates** | - |
| 5. Act, per environment en documenttype | Swagger UI, `POST /publication-acts` | De environment |

## Vooraf

Je hebt een gebruiker nodig met de rol **Technisch Beheerder** of **Superuser**, want alleen die rollen mogen een
environment aanmaken. Zo'n gebruiker maak je aan met de CLI, zoals beschreven in
[Gebruikers en rechten](gebruikers-en-rechten.md#de-eerste-gebruiker-aanmaken).

## Werken in de Swagger UI

De Swagger UI staat op `/docs` van de API, bijvoorbeeld `https://api.example.nl/docs`. Daar kun je ieder endpoint
direct vanuit de browser aanroepen.

1. Klik rechtsboven op **Authorize**. Vul bij `username` je e-mailadres en bij `password` je wachtwoord in, en klik
   op **Authorize**. Swagger stuurt je token daarna met iedere aanvraag mee.
2. De endpoints zijn gegroepeerd per onderwerp. Die voor het inrichten staan onder **Publication Environments**,
   **Publication AOJ** en **Publication Acts**.
3. Klap het endpoint open en klik op **Try it out**. Vervang de inhoud van **Request body** door de JSON uit de stap
   in dit document en klik op **Execute**.
4. Het antwoord van de API staat eronder bij **Server response**. Code 200 betekent dat het gelukt is.

## 1. Environment

Een environment is een doelomgeving waarnaar je publiceert, zoals de pre-productie- of de productieomgeving van de
LVBB.

Gebruik `POST /publication-environments` onder **Publication Environments**, met bijvoorbeeld deze request body.

```json
{
  "title": "Pre-productie",
  "code": "PRE",
  "description": "Pre-productieomgeving van de LVBB",
  "province_id": "pv28",
  "authority_id": "00000001234567890000",
  "submitter_id": "00000001234567890000",
  "frbr_country": "nl",
  "frbr_language": "nld",
  "has_state": true,
  "can_validate": true,
  "can_publicate": true
}
```

De API antwoordt met het id van de nieuwe environment. Dat heb je in stap 5 nodig.

```json
{"id": "11a9f07c-fdb9-4f50-8c61-21f845b68ec9"}
```

| Veld | Betekenis |
|---|---|
| `title`, `description` | Naam (minstens 3 tekens) en omschrijving |
| `code` | Verplicht. Korte, unieke code (maximaal 32 tekens), bijvoorbeeld `PRE` of `PROD`. Hiermee koppel je de KOOP-instellingen aan de environment, zoals beschreven in stap 2 |
| `province_id` | TOOI-code van de provincie, bijvoorbeeld `pv28` voor Zuid-Holland. Wordt gebruikt in de FRBR-identificaties |
| `authority_id` | OIN van het bevoegd gezag, voor de aanlevering bij de LVBB |
| `submitter_id` | OIN van de aanleverende partij |
| `frbr_country`, `frbr_language` | Land en taal in de FRBR-identificaties, namelijk `nl` en `nld` |
| `has_state` | Houdt de environment bij wat er is gepubliceerd? Zet dit aan voor een echte LVBB-omgeving, zodat een volgende publicatie voortbouwt op de vorige, zoals beschreven in [State en vergrendeling](publicaties.md#state-en-vergrendeling). Dit kun je later niet meer wijzigen |
| `can_validate` | Mogen er validatiepakketten worden gemaakt? |
| `can_publicate` | Mogen er publicatiepakketten worden gemaakt? |

Bij `has_state: true` maakt de API meteen een lege, actieve state voor de environment aan. Een nieuwe environment
is actief en niet vergrendeld.

Velden wijzig je later met `POST /publication-environments/{environment_id}`, waarbij je alleen de velden meestuurt
die veranderen. `has_state` kan daar niet bij. Met `"is_active": false` zet je een environment buiten gebruik.

## 2. KOOP-instellingen

Voor PDF-voorbeelden en voor elke publicatie na de eerste (met renvooi) gebruikt de API de services van KOOP. De
API-sleutel en URL's daarvan stel je per environment in als omgevingsvariabelen van de API, met de `code` uit
stap 1 in de naam.

```env
PUBLICATION_KOOP__PRE__API_KEY="..."
PUBLICATION_KOOP__PRE__RENVOOI_API_URL="https://renvooiservice-eto.overheid.nl"
PUBLICATION_KOOP__PRE__PREVIEW_API_URL="https://besluitpreviewservice-eto.overheid.nl"
```

De code in de naam van de variabele moet precies gelijk zijn aan de `code` van de environment, inclusief
hoofdletters. Na het wijzigen van deze instellingen moet je de API herstarten. Alle KOOP-variabelen staan
in [Omgevingsvariabelen](configuratie-omgevingsvariabelen.md#publicaties-en-koop).

## 3. Ambtsgebied

Het ambtsgebied (*area of jurisdiction*, AOJ) is het gebied waarvoor de provincie bevoegd is. Het geldt voor de hele
installatie, dus niet per environment.

Gebruik `POST /publication-aoj` onder **Publication AOJ**, met bijvoorbeeld deze request body.

```json
{
  "administrative_borders_id": "PV28",
  "administrative_borders_domain": "NL.BI.BestuurlijkGebied",
  "administrative_borders_date": "2025-01-01"
}
```

| Veld | Betekenis |
|---|---|
| `administrative_borders_id` | Code van het bestuurlijk gebied, bijvoorbeeld `PV28` |
| `administrative_borders_domain` | Domein van die code, namelijk `NL.BI.BestuurlijkGebied` |
| `administrative_borders_date` | Datum waarop de grenzen gelden (`JJJJ-MM-DD`) |

Een publicatieversie gebruikt het meest recente ambtsgebied dat al bestond toen de versie werd aangemaakt. Maak het
ambtsgebied daarom aan vóór de eerste versie. Zonder ambtsgebied kan er geen pakket worden gemaakt. Een ambtsgebied
kan niet worden gewijzigd. Veranderen de grenzen, maak dan een nieuw ambtsgebied aan. Bestaande versies blijven het
oude gebruiken.

## 4. Template

Een template bepaalt hoe de beleidsobjecten uit een module samen het document vormen. Een template hoort bij één
documenttype. Publiceer je zowel een omgevingsvisie als een programma, dan heb je er dus minstens twee nodig.

Je maakt een template in de frontend, onder **Publicatietemplates** in het menu van het beheergedeelte. Klik daar op
de knop om een nieuw template toe te voegen. De velden in het formulier komen overeen met de velden van de API.

| Veld in de frontend | Veld in de API | Betekenis |
|---|---|---|
| Instrument | `document_type` | Het documenttype, `omgevingsvisie` of `programma` |
| Titel, Omschrijving | `title`, `description` | Naam en omschrijving van het template |
| Text template | `text_template` | Het Jinja2-sjabloon voor het hele document |
| Object types | `object_types` | De objecttypen die in het document thuishoren |
| Object templates | `object_templates` | Per objecttype het sjabloon voor één object |
| Field maps | `object_field_map` | Per objecttype de velden die in de sjablonen beschikbaar zijn |

Een minimaal template voor een omgevingsvisie met alleen de algemene tekst en de ambities ziet er zo uit.

| Veld | Waarde |
|---|---|
| Instrument | `omgevingsvisie` |
| Object types | `visie_algemeen`, `ambitie` |
| Field maps | `title` en `description`, voor beide objecttypen |
| Object template voor `visie_algemeen` | `<h1>{{ o.title }}</h1>{{ o.description \| default("", true) }}` |
| Object template voor `ambitie` | `<h2>{{ o.title }}</h2><!--[OBJECT-CODE:{{ o.code }}]-->{{ o.description \| default("", true) }}` |

Het text template plaatst eerst de algemene tekst en daarna alle ambities, gesorteerd op titel.

```jinja
<div data-hint-element="divisietekst"><object code="visie_algemeen-1" /></div>
{% for o in ambitie | sort(attribute="title") %}<object code="{{ o.code }}" />{% endfor %}
```

In de praktijk is een template veel uitgebreider. Hoe de sjablonen en velden samenwerken, staat in
[Publicaties](publicaties.md#templates).

Zonder frontend maak je een template met `POST /publication-templates` onder **Publication Templates** in de Swagger
UI. De request body bevat dezelfde velden, met de namen uit de kolom "Veld in de API".

## 5. Act

Een act is het juridische werk, de regeling, waarin het beleid wordt gepubliceerd. Een act hoort bij één
environment en één documenttype.

Gebruik `POST /publication-acts` onder **Publication Acts**, met het id van de environment uit stap 1.

```json
{
  "environment_id": "11a9f07c-fdb9-4f50-8c61-21f845b68ec9",
  "document_type": "omgevingsvisie",
  "title": "Omgevingsvisie Zuid-Holland"
}
```

De API antwoordt met een getal als id, bijvoorbeeld `{"id": 1}`. Daarbij vult de API zelf twee dingen in.

- De FRBR-identificatie van het werk bestaat uit `province_id` en `frbr_country` van de environment, het huidige
  jaar en een volgnummer per documenttype (`work_other`, bijvoorbeeld `omgevingsvisie-1`).
- De metadata (`meta_data`) komt uit `publication.act_defaults` in `config/main.yml`.

De officiële titel en de citeertitel zijn in die standaardwaarden leeg. Vul ze in met `POST /publication-acts/{act_id}`.
Je stuurt daarbij de volledige `meta_data` mee, dus ook de onderwerpen (`subjects`) en rechtsgebieden
(`jurisdictions`). Haal die eerst op met `GET /publication-acts/{act_id}`, neem ze over en pas ze zo nodig aan.

```json
{
  "meta_data": {
    "official_title": "Omgevingsvisie van de provincie Zuid-Holland",
    "quote_title": "Omgevingsvisie Zuid-Holland",
    "subjects": ["ruimtelijke_ordening", "water", "natuur_en_milieu"],
    "jurisdictions": ["omgevingsrecht"]
  }
}
```

De waarden van `subjects` en `jurisdictions` komen uit de STOP-waardelijsten. Een onbekende waarde leidt pas bij
het maken van een pakket tot een fout.

Gebruik per environment en documenttype één act en blijf die voor alle publicaties gebruiken. Elke volgende
publicatie is dan een wijziging van dezelfde regeling.

## Later aanpassen

Na het opzetten kom je geregeld terug bij deze gegevens.

| Onderdeel | Wanneer | Wat je doet |
|---|---|---|
| Template | De opmaak of inhoud van het document moet anders | Pas het template aan in de frontend, onder **Publicatietemplates**. Er komt geen nieuwe versie. Het volgende pakket van iedere publicatie die het template gebruikt, gebruikt meteen de nieuwe inhoud |
| Template | Je wilt een nieuwe opzet naast de oude, bijvoorbeeld "Omgevingsvisie 2026" | Maak in de frontend een nieuw template aan en kies het bij het bewerken van de publicatie. Zet het oude template daarna op inactief, zodat het niet meer gekozen kan worden |
| Ambtsgebied | De bestuurlijke grenzen veranderen | Maak een nieuw ambtsgebied aan. Nieuwe publicatieversies gebruiken het meest recente, en bestaande versies houden het oude |
| Act | De officiële titel, citeertitel of onderwerpen veranderen | Werk `meta_data` bij met `POST /publication-acts/{act_id}`. Maak geen nieuwe act aan voor hetzelfde documenttype. Die zou de bestaande regeling moeten intrekken, en dat wordt nog niet ondersteund |
| Environment | Je publiceert naar een nieuwe doelomgeving | Maak een environment aan met eigen KOOP-instellingen, en daarbij per documenttype een act. |

## Controleren

De templates zie je in de frontend onder **Publicatietemplates**. De rest controleer je in de Swagger UI met de
lijst-endpoints `GET /publication-environments`, `GET /publication-aoj` en `GET /publication-acts`.

## Standaardteksten

Een nieuwe publicatieversie krijgt besluitteksten (aanhef, slot, artikelen) uit `publication.bill_defaults` in
`config/main.yml`, en een act krijgt zijn metadata uit `publication.act_defaults`. Deze standaardwaarden bevatten de
teksten van de Provincie Zuid-Holland. Gebruik je de API voor een andere organisatie, pas ze dan aan voordat je
publiceert. De velden staan beschreven in [Config: `main.yml`](config-main-yml.md#publication).

## Verder

Hiermee is publiceren opgezet. Hoe je vanuit een module een publicatie, een versie en een pakket maakt, staat in
[Publicaties](publicaties.md#werkwijze).
