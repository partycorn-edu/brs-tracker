from fastapi import APIRouter, Depends, HTTPException

from ..config import settings
from ..models import User
from .auth import owner_user

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/update")
def request_update(_: User = Depends(owner_user)):
    """Контейнер сам себя не обновляет: ставим метку, а скрипт на сервере (watch.sh) делает pull и перезапуск."""
    try:
        settings.update_flag.parent.mkdir(parents=True, exist_ok=True)
        settings.update_flag.write_text("1")
    except OSError:
        raise HTTPException(500, "Не получилось запросить обновление")
    return {"ok": True}
