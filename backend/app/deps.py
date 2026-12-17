from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import open_session
from app.models import User
from app.security import decode_token


def get_db():
    db = open_session()
    try:
        yield db
    finally:
        db.close()


def get_current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_token(token)
    try:
        user_id = int(payload.get("sub"))
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Sign in to continue.") from exc
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return user


def require_roles(*roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="You do not have permission to do that.")
        return user

    return dependency
