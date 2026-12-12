"""Раз в минуту проверяет, не пора ли слать сводку или личное напоминание."""
import asyncio
import logging
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select

from . import pulse_sync, push
from .db import SessionLocal
from .models import Km, NotifLog, NotifPrefs, PushSub, Subject, Task
from .reminders import build_ask, build_digest, build_evening, collect

log = logging.getLogger("brs.scheduler")
DIGEST_WINDOW = timedelta(hours=3)  # если сервер проспал время сводки, ещё можно догнать
REMIND_WINDOW = timedelta(hours=12)
ASK_ACTIONS = [{"action": "done", "title": "Сдал"}, {"action": "snooze", "title": "Напомнить завтра"}]


def tick(now_utc: datetime | None = None, send=push.send) -> int:
    """Одна проверка. Возвращает число отправленных уведомлений."""
    now_utc = now_utc or datetime.now(timezone.utc)
    sent = 0
    with SessionLocal() as db:
        db.execute(delete(NotifLog).where(NotifLog.sent_at < now_utc.replace(tzinfo=None) - timedelta(days=30)))
        for prefs in db.scalars(select(NotifPrefs).where(NotifPrefs.enabled)).all():
            subs = db.scalars(select(PushSub).where(PushSub.user_id == prefs.user_id)).all()
            if not subs:
                continue
            if prefs.mute_until and prefs.mute_until > now_utc.astimezone(timezone.utc).replace(tzinfo=None):
                continue
            try:
                tz = ZoneInfo(prefs.tz)
            except Exception:
                tz = ZoneInfo("UTC")
            now = now_utc.astimezone(tz)
            seen = lambda key: db.scalar(select(NotifLog.id).where(NotifLog.user_id == prefs.user_id, NotifLog.key == key)) is not None
            mark = lambda key: (db.add(NotifLog(user_id=prefs.user_id, key=key)), db.commit())
            rows = lambda m: db.scalars(select(m).where(m.user_id == prefs.user_id)).all()

            hh, mm = map(int, prefs.digest_time.split(":"))
            start = datetime.combine(now.date(), time(hh, mm), tz)
            key = f"digest:{now.date()}"
            if start <= now < start + DIGEST_WINDOW and (prefs.weekends or now.weekday() < 5) and not seen(key):
                mark(key)
                items = collect(rows(Subject), rows(Km), rows(Task), prefs.skip_secured)
                msg = build_digest(items, now.date(), prefs.big_lead)
                if msg:
                    sent += send(db, subs, msg[0], msg[1], tag="digest")
                week = sum(1 for i in items if 0 < (i.due - now.date()).days <= 7)
                wkey = "overload:{}-{}".format(*now.isocalendar()[:2])
                if prefs.overload and week >= 4 and not seen(wkey):
                    mark(wkey)
                    sent += send(db, subs, "Впереди завал", f"Сроков за неделю: {week}. Начни что-то заранее.", tag="overload")
                for it in items:  # «Ну что, сдал?»: на следующий день после срока и ещё раз, если просили напомнить
                    n = (now.date() - it.due).days
                    base = f"ask:{it.kind}:{it.ref}"
                    if it.kind and 1 <= n <= 3 and (n == 1 and not seen(base) or seen(f"{base}:again:{now.date()}")):
                        mark(base)
                        title, body = build_ask(it, n)
                        sent += send(db, subs, title, body, tag=base, act={"kind": it.kind, "id": it.ref, "src": "ask"}, actions=ASK_ACTIONS)
                for k in rows(Km):
                    if not prefs.wait_days or k.status != "wait" or not k.wait_since:
                        continue
                    n = (now.date() - k.wait_since).days
                    skey = f"stale:{k.id}:{n // prefs.wait_days}"
                    if n >= prefs.wait_days and not seen(skey):
                        mark(skey)
                        sent += send(db, subs, "Оценка зависла", f"{k.title}: ждёт уже {n} дн. Стоит уточнить.", tag=f"stale-{k.id}")

            if prefs.evening:
                eh, em = map(int, prefs.evening_time.split(":"))
                estart = datetime.combine(now.date(), time(eh, em), tz)
                ekey = f"evening:{now.date()}"
                if estart <= now < estart + DIGEST_WINDOW and not seen(ekey):
                    mark(ekey)
                    items = collect(rows(Subject), rows(Km), rows(Task), prefs.skip_secured)
                    msg = build_evening(items, now.date())
                    if msg:
                        sent += send(db, subs, msg[0], msg[1], tag="evening")

            for t in rows(Task):
                if t.done or not t.remind_at:
                    continue
                at = datetime.fromisoformat(t.remind_at).replace(tzinfo=tz)
                key = f"remind:{t.id}:{t.remind_at}"
                if at <= now < at + REMIND_WINDOW and not seen(key):
                    mark(key)
                    sent += send(db, subs, "Напоминание", t.title, tag=f"task-{t.id}", act={"kind": "task", "id": t.id, "src": "remind"}, actions=[{"action": "done", "title": "Готово"}, {"action": "snooze", "title": "Завтра"}])
    return sent


async def run() -> None:
    while True:
        try:
            await asyncio.to_thread(tick)
        except Exception:
            log.exception("ошибка планировщика")
        try:
            # баллы из Пульса: своим ходом, чтобы не зависеть от уведомлений
            await asyncio.to_thread(pulse_sync.tick)
        except Exception:
            log.exception("ошибка синхронизации с Пульсом")
        await asyncio.sleep(60)
