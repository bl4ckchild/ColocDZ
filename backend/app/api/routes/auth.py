"""Routes d'authentification : inscription, connexion, profil courant."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token
from app.schemas.auth import Token, UserCreate, UserRead
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["authentification"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Username déjà utilisé"}},
)
def register(data: UserCreate, db: DbSession) -> UserRead:
    try:
        user = auth_service.register_user(db, data.username, data.password)
    except auth_service.UsernameAlreadyTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ce nom d'utilisateur est déjà pris",
        ) from None
    return UserRead.model_validate(user)


@router.post(
    "/login",
    response_model=Token,
    responses={401: {"description": "Identifiants incorrects"}},
)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> Token:
    user = auth_service.authenticate_user(db, form.username, form.password)
    if user is None:
        # Même message que le compte existe ou non : pas d'énumération des comptes.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nom d'utilisateur ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(user.id))


@router.get(
    "/me",
    response_model=UserRead,
    responses={401: {"description": "Token absent, invalide ou expiré"}},
)
def me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
