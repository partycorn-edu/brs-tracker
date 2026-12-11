import json
import os
import secrets
import sqlite3
import tempfile
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import AuthSession, Subject, Task, User
from ..schemas import AdminUser, Credentials, Party, PasswordIn, SeenIn, UserOut
from ..security import current_user, hash_password, new_salt, new_token, utcnow

router = APIRouter(prefix="/api/auth", tags=["auth"])


def user_out(u: User) -> dict:
    return {"login": u.login, "admin": u.role != "user", "owner": u.role == "owner", "seen_version": u.seen_version, "party": json.loads(u.party) if u.party else None}


def _start_session(resp: Response, db: Session, user: User) -> None:
    token = new_token()
    if user.login == settings.admin_login and not db.scalar(select(User).where(User.role == "owner")):
        user.role = "owner"
    user.last_seen = utcnow()
    db.add(AuthSession(token=token, user_id=user.id))
    db.commit()
    resp.set_cookie("s", token, max_age=86400 * 180, httponly=True, samesite="lax", secure=settings.cookie_secure)


@router.post("/register", response_model=UserOut)
def register(b: Credentials, resp: Response, db: Session = Depends(get_db)):
    login = b.login.strip().lower()
    if settings.reg_code and b.code != settings.reg_code:
        raise HTTPException(403, "Неверный код приглашения")
    if db.scalar(select(User).where(User.login == login)):
        raise HTTPException(400, "Логин занят")
    salt = new_salt()
    user = User(login=login, salt=salt, pw_hash=hash_password(b.password, salt))
    db.add(user)
    db.commit()
    _start_session(resp, db, user)
    return user_out(user)


@router.post("/login", response_model=UserOut)
def login(b: Credentials, resp: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.login == b.login.strip().lower()))
    if not user or not secrets.compare_digest(user.pw_hash, hash_password(b.password, user.salt)):
        raise HTTPException(401, "Неверный логин или пароль")
    _start_session(resp, db, user)
    return user_out(user)


@router.post("/logout")
def logout(req: Request, resp: Response, db: Session = Depends(get_db)):
    token = req.cookies.get("s")
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token == token))
        db.commit()
    resp.delete_cookie("s")
    return {"ok": True}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user_out(user)


@router.post("/password")
def change_password(b: PasswordIn, req: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if not secrets.compare_digest(user.pw_hash, hash_password(b.old, user.salt)):
        raise HTTPException(400, "Старый пароль неверный")
    user.salt = new_salt()
    user.pw_hash = hash_password(b.new, user.salt)
    _drop_others(db, user, req)  # раз пароль сменён, старые входы на других устройствах закрываем
    db.commit()
    return {"ok": True}


def _drop_others(db: Session, user: User, req: Request) -> None:
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id, AuthSession.token != req.cookies.get("s")))


@router.post("/logout-others")
def logout_others(req: Request, db: Session = Depends(get_db), user: User = Depends(current_user)):
    _drop_others(db, user, req)
    db.commit()
    return {"ok": True}


@router.post("/party", response_model=Party)
def party(b: Party, db: Session = Depends(get_db), user: User = Depends(current_user)):
    # объединяем: полученное на одном устройстве не должно пропасть из-за другого
    old = Party.model_validate_json(user.party) if user.party else Party()
    new = Party(awards=sorted({*old.awards, *b.awards})[:100], closed=sorted({*old.closed, *b.closed})[-500:])
    user.party = new.model_dump_json()
    db.commit()
    return new


@router.post("/seen")
def seen(b: SeenIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    user.seen_version = b.version
    db.commit()
    return {"ok": True}


# забытый пароль без почты: админ выдаёт временный, человек меняет его у себя в настройках
admin = APIRouter(prefix="/api/admin", tags=["admin"])
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"  # без похожих символов


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role == "user":
        raise HTTPException(403, "Только для администратора")
    return user


@admin.get("/users", response_model=list[AdminUser])
def users(db: Session = Depends(get_db), _: User = Depends(admin_user)):
    return db.scalars(select(User).order_by(User.id)).all()


@admin.post("/users/{uid}/reset")
def reset_password(uid: int, db: Session = Depends(get_db), me_: User = Depends(admin_user)):
    target = db.get(User, uid)
    if not target:
        raise HTTPException(404, "Не найдено")
    if me_.role != "owner" and target.role != "user" and target.id != me_.id:
        raise HTTPException(403, "Пароль админа меняет только создатель")
    pw = "".join(secrets.choice(ALPHABET) for _ in range(8))
    target.salt = new_salt()
    target.pw_hash = hash_password(pw, target.salt)
    db.execute(delete(AuthSession).where(AuthSession.user_id == target.id))  # старые входы закрываем
    db.commit()
    return {"login": target.login, "password": pw}


def owner_user(user: User = Depends(current_user)) -> User:
    if user.role != "owner":
        raise HTTPException(403, "Только для создателя")
    return user


def _target(db: Session, uid: int) -> User:
    t = db.get(User, uid)
    if not t or t.role == "owner":
        raise HTTPException(400, "Нельзя изменить этого пользователя")
    return t


@admin.post("/users/{uid}/role")
def toggle_admin(uid: int, db: Session = Depends(get_db), _: User = Depends(owner_user)):
    t = _target(db, uid)
    t.role = "user" if t.role == "admin" else "admin"
    db.commit()
    return {"role": t.role}


@admin.delete("/users/{uid}")
def remove(uid: int, db: Session = Depends(get_db), _: User = Depends(owner_user)):
    db.delete(_target(db, uid))
    db.commit()
    return {"ok": True}


@admin.post("/cleanup")
def cleanup(days: int = Query(90, ge=7), empty: bool = True, inactive: bool = False, dry: bool = True,
            db: Session = Depends(get_db), _: User = Depends(owner_user)):
    old, day = utcnow() - timedelta(days=days), utcnow() - timedelta(days=1)
    found = []
    for u in db.scalars(select(User).where(User.role == "user")):
        seen = u.last_seen or utcnow()
        blank = not db.scalar(select(Subject.id).where(Subject.user_id == u.id).limit(1)) and \
            not db.scalar(select(Task.id).where(Task.user_id == u.id).limit(1))
        if (empty and blank and seen < day) or (inactive and seen < old):
            found.append(u)
    logins = [u.login for u in found]
    if not dry:
        for u in found:
            db.delete(u)
        db.commit()
    return {"logins": logins}


@admin.get("/backup")
def backup(db: Session = Depends(get_db), _: User = Depends(owner_user)):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    src, dst = db.connection().connection.driver_connection, sqlite3.connect(path)
    src.backup(dst)
    dst.execute("DELETE FROM sessions")  # чтобы по копии нельзя было войти
    dst.commit()
    dst.execute("VACUUM")
    dst.close()
    return FileResponse(path, filename=f"brs-{utcnow():%Y%m%d-%H%M}.db", background=BackgroundTask(os.remove, path))
