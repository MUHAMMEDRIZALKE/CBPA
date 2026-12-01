from pydantic_settings import BaseSettings
from pydantic import PostgresDsn, ValidationInfo, field_validator



class Settings(BaseSettings):
    BOT_TOKEN: str

    POSTGRES_SERVER: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    SQLALCHEMY_DATABASE_URI: str | None = None
    @field_validator("SQLALCHEMY_DATABASE_URI", mode="before")
    def assemble_db_connection(cls, v: str | None, info: ValidationInfo) -> str:
        if isinstance(v, str):
            return v
        values = info.data
        return str(PostgresDsn.build(
            scheme="postgresql+psycopg2",
            username=values.get("POSTGRES_USER"),
            password=values.get("POSTGRES_PASSWORD"),
            host=values.get("POSTGRES_SERVER"),
            path=f"{values.get('POSTGRES_DB') or ''}",
        ))
    
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30

    MODEL_TYPE: str = ""  # "open_ai" or "gen_ai"

    OPEN_AI_MODEL_URL: str = ""
    OPEN_AI_MODEL_NAME: str = ""
    OPEN_AI_API_KEY: str = ""

    GEN_AI_API_KEY: str = ""
    GEN_AI_MODEL_NAME: str = ""

    # Price tracker
    PRICE_CHECK_INTERVAL_MINUTES: int = 360  # how often each product is re-checked
    PRICE_CHECK_BATCH_SIZE: int = 50  # max products checked per scheduler tick
    PRICE_CHECK_CONCURRENCY: int = 3  # parallel page fetches during a check
    PRICE_MAX_FAILURES: int = 5  # consecutive failed checks before a product is paused
    PRICE_TRACK_LIMIT_PER_USER: int = 20

settings = Settings()