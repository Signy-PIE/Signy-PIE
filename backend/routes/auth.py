from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from configs.database import get_db
from models import User
from schemas import AuthLoginCredentials, AuthRegisterCredentials, AuthUser
from services.auth import (
    clear_auth_cookie,
    get_current_user,
    hash_password,
    is_password_hash,
    normalize_email,
    set_auth_cookie,
    validate_email,
    verify_user_password,
)
from services.serializers import serialize_auth_user

router = APIRouter()


@router.post("/auth/register", response_model=AuthUser, status_code=201)
async def register(
    payload: AuthRegisterCredentials,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthUser:
    first_name = payload.firstName.strip()
    last_name = payload.lastName.strip()
    email = normalize_email(payload.email)
    password = payload.password

    if not first_name or not last_name or not email or not password:
        raise HTTPException(status_code=400, detail="Tous les champs sont obligatoires.")
    if not validate_email(email):
        raise HTTPException(status_code=400, detail="Adresse email invalide.")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Le mot de passe doit contenir au moins 8 caractères.")

    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user is not None:
        raise HTTPException(status_code=409, detail="Un compte existe déjà avec cet email.")

    user = User(
        nom=last_name,
        prenom=first_name,
        email=email,
        password=hash_password(password),
        premium=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    set_auth_cookie(response, user.id)
    return serialize_auth_user(user)


@router.post("/auth/login", response_model=AuthUser)
async def login(
    payload: AuthLoginCredentials,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthUser:
    email = normalize_email(payload.email)

    user = db.query(User).filter(User.email == email).first()
    if user is None or not verify_user_password(user, payload.password):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect.")

    if not is_password_hash(user.password):
        user.password = hash_password(payload.password)
        db.commit()
        db.refresh(user)

    set_auth_cookie(response, user.id)
    return serialize_auth_user(user)


@router.get("/auth/me", response_model=AuthUser)
async def get_current_authenticated_user(current_user: User = Depends(get_current_user)) -> AuthUser:
    return serialize_auth_user(current_user)


@router.post("/auth/logout", status_code=204)
async def logout(response: Response) -> Response:
    clear_auth_cookie(response)
    response.status_code = 204
    return response
