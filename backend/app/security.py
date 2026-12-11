import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .models import AuthSession, User


def new_salt() -> str:
    return secrets.token_hex(8)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def hash_password(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def current_user(req: Request, db: Session = Depends(get_db)) -> User:
    token = req.cookies.get("s")
    stmt = select(User).join(AuthSession, AuthSession.user_id == User.id).where(AuthSession.token == token)
    user = db.scalar(stmt) if token else None
    if not user:
        raise HTTPException(401, "Нужен вход")
    if not user.last_seen or utcnow() - user.last_seen > timedelta(minutes=1):
        user.last_seen = utcnow()
        db.commit()
    return user
