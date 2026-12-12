import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import pulse, pulse_sync
from ..db import get_db
from ..models import Km, PulseAccount, Subject, User
from ..schemas import PulseDisciplineOut, PulseLinkIn, PulseLoginIn, PulseOut, PulsePrefsIn
from ..security import current_user

router = APIRouter(prefix="/api/pulse", tags=["pulse"])


def _account(db: Session, user: User) -> PulseAccount:
    acc = db.get(PulseAccount, user.id)
    if not acc:
        acc = PulseAccount(user_id=user.id)
        db.add(acc)
        db.commit()
    return acc


def _out(db: Session, acc: PulseAccount) -> PulseOut:
    subjects = db.scalar(select(func.count()).select_from(Subject)
                         .where(Subject.user_id == acc.user_id, Subject.pulse_id != "")) or 0
    kms = db.scalar(select(func.count()).select_from(Km)
                    .where(Km.user_id == acc.user_id, Km.pulse_id != "")) or 0
    links = json.loads(acc.links or "{}") if acc.links else {}
    seen = json.loads(acc.last_seen or "[]") if acc.last_seen else []
    disciplines = [
        PulseDisciplineOut(
            id=d.get("id", ""),
            name=d.get("name", ""),
            kms=int(d.get("kms") or 0),
            ctl=float(d.get("ctl") or 0),
            url=d.get("url", ""),
            link=str(links.get(d.get("id", ""), "auto")),
        )
        for d in seen if d.get("id")
    ]
    return PulseOut(
        status=acc.status,
        need_code=acc.status == "code",
        login=acc.login,
        message=acc.message,
        auto=acc.auto,
        scores=acc.scores,
        push_changes=acc.push_changes,
        every_min=acc.every_min,
        last_sync=acc.last_sync,
        subjects=subjects,
        kms=kms,
        disciplines=disciplines,
    )


@router.get("", response_model=PulseOut)
def status(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return _out(db, _account(db, user))


@router.post("/login", response_model=PulseOut)
async def login(b: PulseLoginIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Вход в Пульс: логин и пароль, при необходимости — код с почты."""
    acc = _account(db, user)
    try:
        if b.code.strip():
            await pulse.finish_login(db, acc, b.code)
        else:
            if not b.password:
                raise HTTPException(400, "Введи пароль МИРЭА")
            await pulse.start_login(db, acc, b.login.strip(), b.password)
    except pulse.PulseError as e:
        raise HTTPException(400, str(e))
    return _out(db, acc)


@router.post("/sync")
async def sync(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Сразу забрать баллы и работы СДО из Пульса."""
    acc = _account(db, user)
    if acc.status != "ok" or not acc.session:
        raise HTTPException(400, "Сначала войди в Пульс")
    try:
        res = await pulse_sync.sync_account(db, acc)
    except pulse.PulseError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, **res}


@router.put("/prefs", response_model=PulseOut)
def prefs(b: PulsePrefsIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    acc = _account(db, user)
    acc.auto, acc.scores, acc.push_changes, acc.every_min = b.auto, b.scores, b.push_changes, b.every_min
    db.commit()
    return _out(db, acc)


@router.post("/link", response_model=PulseOut)
def link(b: PulseLinkIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Что делать с дисциплиной Пульса: сама найти мою, не трогать или связать вручную."""
    acc = _account(db, user)
    value = b.link.strip()
    if value not in ("auto", "skip") and not value.isdigit():
        raise HTTPException(400, "Непонятная связь дисциплины")
    if value.isdigit() and not db.scalar(select(Subject).where(Subject.id == int(value),
                                                              Subject.user_id == user.id)):
        raise HTTPException(404, "Дисциплина не найдена")
    links = json.loads(acc.links or "{}") if acc.links else {}
    if value == "auto":
        links.pop(b.id, None)
    else:
        links[b.id] = value
    acc.links = json.dumps(links, ensure_ascii=False)
    db.commit()
    return _out(db, acc)


@router.post("/unlink", response_model=PulseOut)
def unlink(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Забыть вход: сессия удаляется, связанные дисциплины и КМ остаются."""
    acc = _account(db, user)
    acc.session = acc.pending = ""
    acc.status = "off"
    acc.message = ""
    acc.last_sync = None
    db.commit()
    return _out(db, acc)
