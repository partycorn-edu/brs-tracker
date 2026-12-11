import logging
import shutil
import time
from collections import deque

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from .auth import owner_user

router = APIRouter(prefix="/api/admin", tags=["admin"])
START = time.time()
LOG: deque[str] = deque(maxlen=50)


class Ring(logging.Handler):
    def emit(self, r):
        LOG.append(self.format(r)[-1500:])


ring = Ring(logging.WARNING)
ring.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s"))
for name in ("", "uvicorn.error"):
    logging.getLogger(name).addHandler(ring)

@router.get("/diag")
def data(db: Session = Depends(get_db), _=Depends(owner_user)):
    one = lambda q: db.execute(text(q)).scalar()
    return {
        "uptime_min": round((time.time() - START) / 60),
        "migration": one("SELECT version_num FROM alembic_version"),
        "db_check": one("PRAGMA quick_check"),
        "counts": {t: one(f"SELECT count(*) FROM {t}") for t in ("users", "subjects", "kms", "tasks", "push_subs")},
        "last_push": one("SELECT max(sent_at) FROM notif_log"),
        "disk_free_mb": shutil.disk_usage(".").free // 2**20,
        "scheduler": settings.scheduler,
        "log": list(LOG),
    }
