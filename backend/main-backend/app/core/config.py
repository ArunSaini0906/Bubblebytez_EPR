from functools import lru_cache
import os


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


class Settings:
    project_name = "Bubblebytez Education API"
    environment = os.getenv("ENVIRONMENT", "development")
    database_url = _normalize_database_url(
        os.getenv("DATABASE_URL")
        or os.getenv("DB_URL")
        or "postgresql+psycopg://bubblebytez:bubblebytez@localhost:5432/bubblebytez"
    )
    jwt_secret = os.getenv("JWT_SECRET", "change-this-secret-before-production")
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))
    jwt_refresh_expire_days = int(os.getenv("JWT_REFRESH_EXPIRE_DAYS", "30"))
    ai_service_url = os.getenv("AI_SERVICE_URL", "http://localhost:8001").rstrip("/")
    cors_origins = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            os.getenv(
                "CORS_ORIGIN",
                "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174",
            ),
        ).split(",")
        if origin.strip()
    ]
    default_admin_email = os.getenv("DEFAULT_ADMIN_EMAIL", "admin@bubblebytez.local")
    default_admin_password = os.getenv("DEFAULT_ADMIN_PASSWORD", "Platform@123")
    rate_limit_requests = int(os.getenv("RATE_LIMIT_REQUESTS", "120"))
    rate_limit_window_seconds = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))


@lru_cache
def get_settings() -> Settings:
    return Settings()
