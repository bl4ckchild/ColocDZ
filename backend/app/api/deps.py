"""Dépendances communes des routes : session de base et utilisateur authentifié."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import InvalidTokenError, decode_access_token
from app.models import User

# tokenUrl : permet aussi de se connecter depuis le bouton « Authorize » de /docs.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentification requise ou session expirée",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    db: DbSession, token: Annotated[str | None, Depends(oauth2_scheme)]
) -> User:
    """Utilisateur du JWT `Authorization: Bearer`, sinon 401."""
    if not token:
        raise _unauthorized()
    try:
        user_id = decode_access_token(token)
    except InvalidTokenError:
        raise _unauthorized() from None
    user = db.get(User, user_id)
    if user is None:
        raise _unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
