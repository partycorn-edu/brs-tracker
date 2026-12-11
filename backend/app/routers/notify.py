from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import push
from ..db import get_db
from ..models import NotifPrefs, PushSub, User
from ..schemas import EndpointIn, MuteIn, PrefsIn, PrefsOut, PushSubIn
from ..security import current_user

router = APIRouter(prefix="/api", tags=["notify"])


def _devices(db: Session, user: User) -> int:
    return db.scalar(select(func.count()).select_from(PushSub).where(PushSub.user_id == user.id)) or 0


@router.get("/push/key")
def push_key(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return {"key": push.public_key(db)}


@router.post("/push/subscribe")
def subscribe(b: PushSubIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    sub = db.scalar(select(PushSub).where(PushSub.endpoint == b.endpoint))
    if sub:  # устройство могло сменить владельца или ключи
        sub.user_id, sub.p256dh, sub.auth = user.id, b.keys.p256dh, b.keys.auth
    else:
        db.add(PushSub(user_id=user.id, endpoint=b.endpoint, p256dh=b.keys.p256dh, auth=b.keys.auth))
    db.commit()
    return {"devices": _devices(db, user)}


@router.post("/push/unsubscribe")
def unsubscribe(b: EndpointIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    db.execute(delete(PushSub).where(PushSub.endpoint == b.endpoint, PushSub.user_id == user.id))
    db.commit()
    return {"devices": _devices(db, user)}


@router.post("/push/test")
def push_test(db: Session = Depends(get_db), user: User = Depends(current_user)):
    subs = db.scalars(select(PushSub).where(PushSub.user_id == user.id)).all()
    if not subs:
        raise HTTPException(400, "Нет подключённых устройств")
    n = push.send(db, subs, "Проверка", "Уведомления работают", tag="test")
    if not n:
        raise HTTPException(502, "Служба уведомлений не приняла сообщение")
    return {"sent": n}


@router.get("/notify/prefs", response_model=PrefsOut)
def get_prefs(db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = db.get(NotifPrefs, user.id)
    base = PrefsIn() if not p else PrefsIn.model_validate(p, from_attributes=True)
    return PrefsOut(**base.model_dump(), devices=_devices(db, user), mute_until=p.mute_until if p else None)


@router.put("/notify/prefs", response_model=PrefsOut)
def put_prefs(b: PrefsIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = db.get(NotifPrefs, user.id) or NotifPrefs(user_id=user.id)
    for k, v in b.model_dump().items():
        setattr(p, k, v)
    db.add(p)
    db.commit()
    return PrefsOut(**b.model_dump(), devices=_devices(db, user), mute_until=p.mute_until)


@router.post("/notify/mute")
def mute(b: MuteIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    p = db.get(NotifPrefs, user.id) or NotifPrefs(user_id=user.id)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    p.mute_until = now + timedelta(hours=b.hours) if b.hours else None
    db.add(p)
    db.commit()
    return {"mute_until": p.mute_until}
