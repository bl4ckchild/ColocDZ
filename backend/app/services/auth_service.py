"""Logique métier de l'authentification : inscription et connexion (UC-01)."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import User


class UsernameAlreadyTaken(Exception):
    """Le username demandé existe déjà (409)."""


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def register_user(db: Session, username: str, password: str) -> User:
    if get_user_by_username(db, username) is not None:
        raise UsernameAlreadyTaken(username)

    user = User(username=username, password_hash=hash_password(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        # Deux inscriptions simultanées : l'index unique tranche.
        db.rollback()
        raise UsernameAlreadyTaken(username) from exc
    db.refresh(user)
    return user


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    """Retourne l'utilisateur si les identifiants sont corrects, sinon None."""
    user = get_user_by_username(db, username)
    if not verify_password(password, user.password_hash if user else None):
        return None
    return user
