from pathlib import Path
from functools import lru_cache
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]
DATASETS = ('cicids2017', 'cse_cic_ids2018', 'unsw_nb15')


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT/'.env', extra='ignore', case_sensitive=False)
    database_url: SecretStr
    jwt_secret: SecretStr
    project_root: Path = ROOT
    default_dataset: str = 'cicids2017'
    access_token_minutes: int = Field(default=30, ge=5, le=120)
    max_batch_records: int = Field(default=64, ge=1, le=256)
    max_request_bytes: int = Field(default=2_097_152, ge=1024, le=10_485_760)
    cors_origins: str = 'http://localhost:5176,http://127.0.0.1:5176'
    monitor_api_base: str = 'http://127.0.0.1:8126'

    @field_validator('database_url')
    @classmethod
    def postgres_only(cls, value):
        if not value.get_secret_value().startswith('postgresql+psycopg://'):
            raise ValueError('Use a PostgreSQL psycopg SQLAlchemy URL')
        return value

    @field_validator('jwt_secret')
    @classmethod
    def strong_secret(cls, value):
        raw = value.get_secret_value()
        if len(raw) < 32 or 'replace' in raw.lower() or 'change-me' in raw.lower():
            raise ValueError('JWT_SECRET must be a generated secret of at least 32 characters')
        return value

    @field_validator('default_dataset')
    @classmethod
    def supported(cls, value):
        if value not in DATASETS:
            raise ValueError('Unsupported default dataset')
        return value


@lru_cache
def get_settings():
    return Settings()
