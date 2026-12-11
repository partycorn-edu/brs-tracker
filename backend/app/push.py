"""Web Push: ключи VAPID и отправка."""
import base64
import json
import logging

from py_vapid import Vapid
from pywebpush import WebPushException, webpush
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from sqlalchemy.orm import Session

from .config import settings
from .models import PushSub, Secret

log = logging.getLogger("brs.push")
_cache: dict = {}


def _vapid(db: Session) -> tuple[Vapid, str]:
    """Ключи создаются при первом обращении и лежат в базе."""
    if _cache:
        return _cache["v"], _cache["pub"]
    row = db.get(Secret, "vapid_pem")
    if row:
        v = Vapid.from_pem(row.value.encode())
    else:
        v = Vapid()
        v.generate_keys()
        db.add(Secret(key="vapid_pem", value=v.private_pem().decode()))
        db.commit()
    raw = v.public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    _cache.update(v=v, pub=base64.urlsafe_b64encode(raw).rstrip(b"=").decode())
    return _cache["v"], _cache["pub"]


def public_key(db: Session) -> str:
    return _vapid(db)[1]


def send(db: Session, subs: list[PushSub], title: str, body: str, tag: str = "brs", url: str = "/", actions: list | None = None, act: dict | None = None) -> int:
    """Шлёт на все устройства. Мёртвые подписки удаляет. Возвращает число доставленных."""
    v, _ = _vapid(db)
    payload = json.dumps({"title": title, "body": body, "tag": tag, "url": url, "actions": actions or [], "act": act}, ensure_ascii=False)
    ok = 0
    for s in subs:
        try:
            webpush(
                subscription_info={"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}},
                data=payload, vapid_private_key=v, vapid_claims={"sub": settings.vapid_subject}, ttl=6 * 3600,
            )
            ok += 1
        except WebPushException as e:
            code = e.response.status_code if e.response is not None else None
            if code in (404, 410):
                db.delete(s)  # устройство отписалось
            else:
                log.warning("push не ушёл: %s", e)
        except Exception as e:  # сеть и прочее
            log.warning("push не ушёл: %s", e)
    db.commit()
    return ok
