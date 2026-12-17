import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException

ALGORITHM = "HS256"
PBKDF2_ROUNDS = 200_000


def secret_key() -> str:
    return os.getenv("SECRET_KEY", "dev-only-accessflow-change-me")


def token_minutes() -> int:
    return int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, rounds, salt, digest = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds))
        return secrets.compare_digest(check.hex(), digest)
    except (ValueError, AttributeError):
        return False


def create_access_token(user_id: int, role: str, minutes: int | None = None, expired: bool = False) -> str:
    if expired:
        exp = datetime.now(timezone.utc) - timedelta(minutes=5)
    else:
        exp = datetime.now(timezone.utc) + timedelta(minutes=minutes if minutes is not None else token_minutes())
    payload = {"sub": str(user_id), "role": role, "exp": exp}
    return jwt.encode(payload, secret_key(), algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, secret_key(), algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Your session has ended. Sign in again.") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Sign in to continue.") from exc
