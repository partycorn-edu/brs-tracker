from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import News, NewsHidden, User
from ..security import current_user
from .auth import owner_user

router = APIRouter(prefix="/api", tags=["news"])


class NewsIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    body: str = Field("", max_length=1000)

    @field_validator("title", "body", mode="before")
    @classmethod
    def strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class NewsOut(NewsIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


@router.get("/news", response_model=list[NewsOut])
def visible(db: Session = Depends(get_db), user: User = Depends(current_user)):
    hidden = select(NewsHidden.news_id).where(NewsHidden.user_id == user.id)
    return db.scalars(select(News).where(News.id.not_in(hidden)).order_by(News.id.desc())).all()


@router.post("/news/{nid}/hide")
def hide(nid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if db.get(News, nid) and not db.get(NewsHidden, (user.id, nid)):
        db.add(NewsHidden(user_id=user.id, news_id=nid))
        db.commit()
    return {"ok": True}


@router.get("/admin/news", response_model=list[NewsOut])
def all_news(db: Session = Depends(get_db), _: User = Depends(owner_user)):
    return db.scalars(select(News).order_by(News.id.desc())).all()


@router.post("/admin/news", response_model=NewsOut)
def create(b: NewsIn, db: Session = Depends(get_db), _: User = Depends(owner_user)):
    obj = News(**b.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/admin/news/{nid}")
def remove(nid: int, db: Session = Depends(get_db), _: User = Depends(owner_user)):
    obj = db.get(News, nid)
    if not obj:
        raise HTTPException(404, "Не найдено")
    db.delete(obj)
    db.commit()
    return {"ok": True}
