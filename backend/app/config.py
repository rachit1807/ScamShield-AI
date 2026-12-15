import os
from functools import lru_cache
from pathlib import Path
from secrets import token_urlsafe

from dotenv import dotenv_values
from pydantic import BaseModel, SecretStr


class Settings(BaseModel):
    app_env: str = "development"
    database_url: str = "sqlite:///./scamshield.db"
    jwt_secret: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    ocr_languages: str = "eng+hin"
    tesseract_cmd: str = ""
    bootstrap_admin_email: str = ""
    bootstrap_admin_password: SecretStr = SecretStr("")
    model_path: Path = Path(__file__).resolve().parents[2] / "ml/artifacts/model.joblib"
    max_upload: int = 5 * 1024 * 1024

    @property
    def origins(self):
        return [
            part.strip().rstrip("/")
            for part in self.cors_origins.split(",")
            if part.strip()
        ]


@lru_cache
def settings():
    env = {**dotenv_values(".env"), **os.environ}
    result = Settings(
        **{
            key: env[key.upper()]
            for key in Settings.model_fields
            if env.get(key.upper()) is not None
        }
    )
    if result.app_env == "production":
        if (
            len(result.jwt_secret) < 32
            or not result.origins
            or any(
                not item.startswith("https://") or "*" in item
                for item in result.origins
            )
        ):
            raise RuntimeError(
                "Production requires a 32-character JWT secret and explicit HTTPS CORS origins"
            )
        if result.database_url.startswith("sqlite"):
            raise RuntimeError("Production requires PostgreSQL")
        if not result.model_path.is_file():
            raise RuntimeError("Production model is missing")
    elif not result.jwt_secret:
        result.jwt_secret = token_urlsafe(48)
    return result
