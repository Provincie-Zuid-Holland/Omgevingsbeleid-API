from typing import Any, Self

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class KoopSettings(BaseModel):
    # API-sleutel voor de KOOP-services
    API_KEY: str
    # URL van de renvooiservice van KOOP (wijzigingsmarkeringen)
    RENVOOI_API_URL: str
    # URL van de besluitpreviewservice van KOOP (PDF-voorbeelden)
    PREVIEW_API_URL: str


class Settings(BaseSettings):
    # Titel in de OpenAPI-documentatie (/docs)
    PROJECT_NAME: str = "Omgevingsbeleid API"
    # Omschrijving in de OpenAPI-documentatie (/docs)
    PROJECT_DESC: str = """
        This API serves all the object that make up the policies 
        of a provincial government. 
        """
    # URL van het logo in de OpenAPI-specificatie (x-logo)
    OPENAPI_LOGO: str = "https://avatars.githubusercontent.com/u/60095455?s=200&v=4"

    # Sleutel waarmee de JWT-tokens worden ondertekend (HS256). Stel in productie een willekeurige waarde van
    # minstens 32 tekens in; de standaardwaarde is onveilig.
    SECRET_KEY: str = "secret-key-which-is-at-least-32-bytes-long"
    # Hoe lang een token na het inloggen geldig blijft, in minuten
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 4

    # Database
    # Alle SQL-queries loggen, voor het debuggen
    SQLALCHEMY_ECHO: bool = False

    # SQLAlchemy-dialect en -driver, bijvoorbeeld postgresql+psycopg of sqlite+pysqlite
    DB_DIALECT: str = "postgresql+psycopg"
    # Host van de database
    DB_HOST: str = "postgres"
    # Poort van de database
    DB_PORT: int = 5432
    # Naam van de database
    DB_NAME: str = "omgevingsbeleid"
    # Gebruikersnaam voor de database
    DB_USER: str = "omgevingsbeleid"
    # Wachtwoord voor de database. initdb en dropdb draaien alleen met een bekend ontwikkelwachtwoord.
    DB_PASS: str = "omgevingsbeleid"

    # Volledige SQLAlchemy-URL van de database. Als deze leeg is, wordt de URL samengesteld uit de
    # DB_*-instellingen; anders worden die genegeerd.
    SQLALCHEMY_DATABASE_URI: str = ""

    @field_validator("SQLALCHEMY_DATABASE_URI", mode="before")
    def assemble_db_connection(cls, v: str | None, info) -> Any:
        if isinstance(v, str) and len(v):
            return v

        values = info.data
        return URL.create(
            values["DB_DIALECT"],
            username=values["DB_USER"],
            password=values["DB_PASS"],
            host=values["DB_HOST"],
            port=values["DB_PORT"],
            database=values["DB_NAME"],
        ).render_as_string(hide_password=False)

    # Dynamic
    # Pad naar de hoofdconfiguratie, relatief ten opzichte van de map waarin de API start
    MAIN_CONFIG_FILE: str = "./config/main.yml"
    # Map met de configuratie van de objecttypen, relatief ten opzichte van de map waarin de API start
    OBJECT_CONFIG_PATH: str = "./config/objects/"

    # Instellingen voor de KOOP-services per publicatieomgeving, met de code van de omgeving als sleutel.
    # In te stellen als PUBLICATION_KOOP__<CODE>__API_KEY enzovoort.
    PUBLICATION_KOOP: dict[str, KoopSettings] = Field(default_factory=dict)
    # Dataset-aanduiding in de OW-bestanden van publicaties
    PUBLICATION_OW_DATASET: str = "provincie Zuid-holland"
    # Gebiedsaanduiding in de OW-bestanden van publicaties
    PUBLICATION_OW_GEBIED: str = "provincie Zuid-holland"
    # Time-out in seconden per verzoek aan de PDF-previewservice van KOOP (uploaden, status, downloaden)
    PUBLICATION_PDF_EXPORT_TIMEOUT_SECONDS: float = 300

    # Afgeleid uit SQLALCHEMY_DATABASE_URI (sqlite of postgresql) om de juiste providers in de Dependency Injector
    # te kiezen. Wordt altijd overschreven, dus stel deze niet zelf in.
    DB_TYPE: str = ""

    @model_validator(mode="after")
    def set_values_for_containers(self) -> Self:
        # "sqlite+pysqlite:///..." → "sqlite"
        # "sqlite:///:memory:" → "sqlite"
        # "postgresql+psycopg://..." → "postgresql", the keys of the Selector providers in ApiContainer
        db_type: str = self.SQLALCHEMY_DATABASE_URI.split("://", 1)[0].split("+")[0]

        valid_db_types: set[str] = {"sqlite", "postgresql"}
        if db_type not in valid_db_types:
            raise RuntimeError(
                f"DB_TYPE `{db_type}` is not supported. Supported databases are {', '.join(valid_db_types)}"
            )
        self.DB_TYPE = db_type

        return self

    model_config = SettingsConfigDict(
        extra="allow",
        case_sensitive=True,
        env_file=".env",
        env_nested_delimiter="__",
    )
