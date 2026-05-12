from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
import hashlib
import bcrypt

from config import JWT_SECRET, JWT_EXPIRE_DAYS
from database import get_db
from models import User

security = HTTPBearer()

def _dbg(event: dict):
    try:
        import os, json, time
        path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "debug-1ee71b.log"))
        payload = {
            "sessionId": "1ee71b",
            "runId": "pre-fix",
            "timestamp": int(time.time() * 1000),
            **event,
        }
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _prehash_password(plain_password: str) -> bytes:
    sha256_hash = hashlib.sha256(plain_password.encode("utf-8")).hexdigest()
    return sha256_hash.encode("utf-8")


def hash_password(plain_password: str) -> str:
    prehashed = _prehash_password(plain_password)
    return bcrypt.hashpw(prehashed, bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    prehashed = _prehash_password(plain_password)
    try:
        return bcrypt.checkpw(prehashed, hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=JWT_EXPIRE_DAYS)
    to_encode = {"sub": str(user_id), "exp": expire}
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm="HS256")
    return encoded_jwt


def decode_token(token: str) -> int:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token",
            )
        return int(user_id)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    token = credentials.credentials
    _dbg({
        "hypothesisId": "H5",
        "location": "backend/auth.py:get_current_user:entry",
        "message": "Auth dependency called",
        "data": {"scheme": credentials.scheme, "tokenLen": len(token) if token else 0},
    })
    user_id = decode_token(token)

    from sqlalchemy import select
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalars().first()

    if user is None:
        _dbg({
            "hypothesisId": "H5",
            "location": "backend/auth.py:get_current_user:not_found",
            "message": "Auth user not found",
            "data": {"userId": user_id},
        })
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    _dbg({
        "hypothesisId": "H5",
        "location": "backend/auth.py:get_current_user:ok",
        "message": "Auth ok",
        "data": {"userId": user_id},
    })
    return user
