import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./chatflow.db")
JWT_SECRET = os.getenv("JWT_SECRET", "CHANGE_ME")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", 7))


def _parse_allowed_origins() -> list[str]:
    origins: list[str] = []

    allowed_origins = os.getenv("ALLOWED_ORIGINS")
    if allowed_origins:
        origins.extend(origin.strip() for origin in allowed_origins.split(",") if origin.strip())

    legacy_origin = os.getenv("ALLOWED_ORIGIN")
    if legacy_origin:
        origins.append(legacy_origin.strip())

    if os.getenv("NODE_ENV", "development") != "production":
        origins.extend(["http://localhost:5500", "http://127.0.0.1:5500"])

    deduped: list[str] = []
    for origin in origins:
        if origin and origin not in deduped:
            deduped.append(origin)

    if deduped:
        return deduped

    return ["http://localhost:5500"]


ALLOWED_ORIGINS = _parse_allowed_origins()
ALLOWED_ORIGIN = ALLOWED_ORIGINS[0]
PORT = int(os.getenv("PORT", 8000))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

NODE_ENV = os.getenv("NODE_ENV", "development")

if NODE_ENV == "production" and JWT_SECRET == "CHANGE_ME":
    raise RuntimeError(
        "Cannot start in production with default JWT_SECRET. "
        "Set JWT_SECRET environment variable."
    )
