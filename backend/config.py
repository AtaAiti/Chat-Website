import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./chatflow.db")
JWT_SECRET = os.getenv("JWT_SECRET", "CHANGE_ME")
JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", 7))
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "http://localhost:5500")
PORT = int(os.getenv("PORT", 8000))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

NODE_ENV = os.getenv("NODE_ENV", "development")

if NODE_ENV == "production" and JWT_SECRET == "CHANGE_ME":
    raise RuntimeError(
        "Cannot start in production with default JWT_SECRET. "
        "Set JWT_SECRET environment variable."
    )
