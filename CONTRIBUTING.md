# Bijdragen aan de Omgevingsbeleid API

<p align="center">
   <img src="https://avatars.githubusercontent.com/u/60095455?s=400&u=72f83477004260f0a11c119f40f27f30c6e4a12c&v=4" alt="Provincie Zuid-Holland" width="200">
</p>

Bedankt voor je interesse om bij te dragen. Dit document beschrijft hoe je een wijziging aanlevert. Hoe het project
in elkaar zit, lees je in de [documentatie](docs/README.md).

## Gedragscode

Dit is een overheidsproject van de Provincie Zuid-Holland. Van iedereen die bijdraagt, verwachten we dat je:

- respectvol en inclusief met anderen omgaat
- feedback opbouwend geeft en openstaat voor feedback
- uitgaat van het belang van de gebruikers en de publieke taak
- openstaat voor andere standpunten en ervaringen

## Ontwikkelomgeving opzetten

Bijdragen lopen via een fork en een pull request. Heb je schrijfrechten op deze repository, dan kun je ook
rechtstreeks een branch in de repository zelf aanmaken.

Fork de repository en kloon je fork. Voeg de oorspronkelijke repository toe als `upstream`, zodat je je branch
kunt bijwerken met de laatste wijzigingen uit `main`:

```bash
git clone https://github.com/<jouw-account>/Omgevingsbeleid-API.git
cd Omgevingsbeleid-API
git remote add upstream https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-API.git
```

Installeer daarna de dependencies en start de API lokaal. De volledige uitleg, inclusief de vereisten, staat in
[Aan de slag](docs/aan-de-slag.md).

```bash
uv sync
cp .env.example .env              # stel SQLALCHEMY_DATABASE_URI="sqlite+pysqlite:///api.db" in
make init-database
make load-fixtures
make run
```

## Werkwijze

1. Maak een branch aan op basis van de laatste `main` van `upstream`.
2. Voer je wijziging door. Sluit aan bij de bestaande stijl en patronen: kijk hoe een vergelijkbaar onderdeel al is
   opgelost en doe het op dezelfde manier.
3. Schrijf nieuwe tests of pas bestaande aan (zie [Testen](docs/testen.md)).
4. Controleer het resultaat:
   ```bash
   make fix      # lintproblemen herstellen en formatteren
   make test     # tests uitvoeren
   ```
5. Push je branch naar je fork en open een pull request naar `main` van
   `Provincie-Zuid-Holland/Omgevingsbeleid-API`.

## Afspraken

  waar iets niet voor zich spreekt.
- **Configuratie boven code**: objecttypen, velden, endpoints en rollen pas je zo veel mogelijk aan via `config/`.
  Zie [Config: `main.yml`](docs/config-main-yml.md) en [Config: objecten](docs/config-objecten.md).
- **Tests**: nieuwe functionaliteit krijgt tests, en een bugfix krijgt een test die de bug aantoont. Tests staan in
  `tests/`, in dezelfde structuur als `app/`.
- **Geen geheimen** in de repository: geen wachtwoorden, API-sleutels, `.env`-bestanden of persoonsgegevens.
- **Documentatie**: verandert er iets aan de werking, de instellingen of de configuratie, werk dan ook `docs/` bij.

## Pull requests

Loop voor het indienen de volgende punten na:

- [ ] `make fix` en `make test` geven geen fouten
- [ ] Tests toegevoegd of aangepast
- [ ] Migratie toegevoegd bij een schemawijziging
- [ ] Documentatie bijgewerkt
- [ ] Geen gevoelige gegevens

## Issues melden

Bugs en wensen meld je via [GitHub Issues](https://github.com/Provincie-Zuid-Holland/Omgevingsbeleid-API/issues).

- **Bug**: beschrijf wat je deed, wat je verwachtte en wat er gebeurde, met eventuele foutmeldingen en je omgeving
  (besturingssysteem, Python-versie, database).
- **Wens**: beschrijf wat je wilt, waarom, en eventueel een idee voor de oplossing.

## Beveiliging

**Meld kwetsbaarheden niet via een openbaar issue**, maar stuur ze rechtstreeks naar jm.moos@pzh.nl.

## Licentie

Dit project valt onder de European Union Public Licence (EUPL) v1.2; zie [LICENSE.md](LICENSE.md).
