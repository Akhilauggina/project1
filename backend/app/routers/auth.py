from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.deps import get_current_user, get_db
from app.models import AccessibilityProfile, User
from app.schemas import LoginIn, RegisterIn
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "institution_id": user.institution_id,
    }


def token_response(user: User) -> dict:
    return {
        "access_token": create_access_token(user.id, user.role),
        "token_type": "bearer",
        "user": user_payload(user),
    }


@router.post("/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with that email already exists.")
    user = User(full_name=body.full_name.strip(), email=email, password_hash=hash_password(body.password), role="user")
    db.add(user)
    db.flush()
    db.add(
        AccessibilityProfile(
            user_id=user.id,
            step_free_only=False,
            avoid_stairs=True,
            avoid_stairs_mandatory=False,
            prefer_ramps=True,
            prefer_elevators=True,
            minimize_walking=False,
            avoid_long_standing=False,
            prefer_accessible_waiting=True,
            staff_assistance=False,
            notes="",
        )
    )
    db.commit()
    db.refresh(user)
    return token_response(user)


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return token_response(user)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_payload(user)
