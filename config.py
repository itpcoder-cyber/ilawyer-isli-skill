"""Runtime configuration for ilawyer-isli-skill."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Skill settings loaded from environment variables."""

    APP_NAME: str = "ilawyer-isli-skill"
    PORT: int = int(os.getenv("PORT", "8001"))

    # ISLI Core internal JWT verification
    JWT_SECRET: str = os.getenv("JWT_SECRET", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")

    # Existing lawyer.wan.ma FastAPI backend base URL.
    LAWYER_API_BASE_URL: str = os.getenv(
        "LAWYER_API_BASE_URL", "https://lawyer.wan.ma/api"
    )

    # Optional service-account fallback. When both are set, the skill can log in
    # to the backend itself if the forwarded ISLI token is rejected.
    LAWYER_SERVICE_EMAIL: str = os.getenv("LAWYER_SERVICE_EMAIL", "")
    LAWYER_SERVICE_PASSWORD: str = os.getenv("LAWYER_SERVICE_PASSWORD", "")
    LAWYER_SERVICE_LOGIN_PATH: str = os.getenv("LAWYER_SERVICE_LOGIN_PATH", "/auth/login")

    # Network / performance knobs
    BACKEND_TIMEOUT: float = float(os.getenv("BACKEND_TIMEOUT", "30"))
    KEEPALIVE_EXPIRY_SECONDS: int = int(os.getenv("KEEPALIVE_EXPIRY_SECONDS", "30"))

    class Config:
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
