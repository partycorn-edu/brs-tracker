"""Связывает баллы Пульса с дисциплинами и КМ и слает push, когда появляется оценка.

Дисциплины ищутся сначала по уже проставленной связи, потом по названию —
чтобы не плодить дубли. Работы СДО прикрепляются к своим КМ по идентификатору
модуля, а если КМ создана руками — по совпадающему названию. У каждой дисциплины
Пульса можно вручную выбрать свою дисциплину или запретить синхронизацию.
"""
import asyncio
import json
import logging
import re
import threading
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import pulse, push
from .db import SessionLocal
from .models import Km, NotifPrefs, PulseAccount, PushSub, Subject
from .security import utcnow

log = logging.getLogger("brs.pulse.sync")
_lock = threading.Lock()  # один запрос на синхронизацию за раз: и фоновый, и ручной


def _norm(text: str) -> str:
    """Название для сравнения: регистр, пробелы, ё и всё в скобках не мешают."""
    return re.sub(r"[\(\[].*$", "", " ".join((text or "").split()).lower()).strip().replace("ё", "е")


def _pts(value: float | None) -> str:
    if value is None:
        return "–"
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def short_grader(name: str) -> str:
    """«Иванов Иван Иванович» → «Иванов И.И.», как в Пульсе показывать неудобно."""
    words = (name or "").split()
    if len(words) < 2:
        return name
    initials = [w if "." in w else w[0].upper() + "." for w in words[1:3]]
    return " ".join([words[0], *initials])


def fill_km(km: Km, pk: pulse.PulseKm, today: date) -> None:
    """Одна работа СДО → поля КМ: баллы, срок, проверка."""
    km.pulse_id = pk.module_id
    if pk.url:
        km.pulse_url = pk.url
    if pk.max_points and pk.max_points > 0:
        km.max_points = round(pk.max_points, 2)
    if pk.due:
        single = km.window_start and km.window_start == km.window_end
        km.window_end = pk.due
        # одна дата срока значит один день: подтягиваем и начало окна
        if single or (km.window_start and km.window_start > pk.due):
            km.window_start = pk.due
    if pk.grader:
        km.grader = pk.grader[:120]
    if pk.checked_at:
        km.checked_at = pk.checked_at
    if pk.feedback:
        km.feedback = pk.feedback[:4000]
    if pk.got is not None:
        km.got = round(pk.got, 2)
        km.status = "done"
        km.wait_since = None
    elif pk.submitted:
        if km.status in ("open", "missed"):  # сдано, но оценки ещё нет
            km.status = "wait"
            km.wait_since = km.wait_since or today
    elif pk.due and pk.due < today and km.status == "open":
        km.status = "missed"  # срок прошёл, в Пульсе работы нет


def apply(db: Session, account: PulseAccount, data: pulse.PulseData, *, send=push.send) -> dict:
    """Вносит данные Пульса в базу и возвращает, что изменилось."""
    uid = account.user_id
    subjects = db.scalars(select(Subject).where(Subject.user_id == uid)).all()
    kms = db.scalars(select(Km).where(Km.user_id == uid)).all()
    before = {k.id: k.got for k in kms}
    links = json.loads(account.links or "{}") if account.links else {}

    by_pulse = {s.pulse_id: s for s in subjects if s.pulse_id}
    by_name = {}
    for s in subjects:
        by_name.setdefault(_norm(s.name), s)
    km_pulse = {k.pulse_id: k for k in kms if k.pulse_id}
    km_name = {}
    for k in kms:
        km_name.setdefault((k.subject_id, _norm(k.title)), k)
    last_pos: dict[int, int] = {}
    for k in kms:
        last_pos[k.subject_id] = max(last_pos.get(k.subject_id, -1), k.pos)

    new_subjects = new_kms = updated_kms = skipped = 0
    today = date.today()
    for ps in data.subjects:
        decision = str(links.get(ps.discipline_id, "auto") or "auto")
        if decision == "skip":  # пользователь сказал эту дисциплину не трогать
            skipped += 1
            old = by_pulse.pop(ps.discipline_id, None)
            if old is not None:
                old.pulse_id = ""
            continue
        subject = None
        if decision.isdigit():
            subject = next((s for s in subjects if s.id == int(decision)), None)
        subject = subject or by_pulse.get(ps.discipline_id) or by_name.get(_norm(ps.name))
        if subject is None:
            subject = Subject(user_id=uid, name=ps.name[:200])
            db.add(subject)
            db.flush()
            new_subjects += 1
        subject.pulse_id = ps.discipline_id
        if ps.kind:  # экзамен или зачёт: Пульс знает точнее, чем значение по умолчанию
            subject.kind = ps.kind
        subject.pulse_ctl = round(ps.ctl, 2)
        if ps.url:
            subject.pulse_url = ps.url
        by_pulse[ps.discipline_id] = subject
        by_name.setdefault(_norm(subject.name), subject)
        if account.scores:  # баллы дисциплины можно оставить ручными
            subject.att = round(ps.att, 2)
            subject.ach = round(ps.ach, 2)
            subject.exam_bonus = round(ps.bonus, 2)
            if ps.exam > 0:  # ноль значит «экзамен ещё не сдан», а не «ноль баллов»
                subject.exam = round(ps.exam, 2)
        for pk in ps.kms:
            km = km_pulse.get(pk.module_id) or km_name.get((subject.id, _norm(pk.title)))
            if km is None:
                last_pos[subject.id] = last_pos.get(subject.id, -1) + 1
                km = Km(user_id=uid, subject_id=subject.id, title=pk.title[:200], pos=last_pos[subject.id])
                db.add(km)
                db.flush()
                km_pulse[pk.module_id] = km
                km_name[(subject.id, _norm(km.title))] = km
                new_kms += 1
            else:
                updated_kms += 1
            fill_km(km, pk, today)

    # что видел Пульс в этот раз — показываем в настройках, чтобы руками решить, что делать
    account.last_seen = json.dumps(
        [{"id": ps.discipline_id, "name": ps.name, "kms": len(ps.kms),
          "ctl": round(ps.ctl, 2), "url": ps.url} for ps in data.subjects],
        ensure_ascii=False,
    )
    db.commit()
    changed = [
        (km, before.get(km.id))
        for km in db.scalars(select(Km).where(Km.user_id == uid, Km.pulse_id != "")).all()
        if km.got is not None and (km.id not in before or before[km.id] != km.got)
    ]
    sent = 0
    # первую синхронизацию не отмечаем: это не изменение, а просто перенос баллов
    if changed and account.push_changes and account.last_sync is not None:
        sent = notify(db, uid, changed, send)
    account.last_sync = utcnow()
    account.status = "ok"
    account.message = ""
    account.student_id = data.student_id or account.student_id
    if data.cookies:  # pymirea мог обновить cookie — сохраняем, чтобы сессия не слетала
        account.session = pulse.encrypt(db, data.cookies)
    db.commit()
    log.info("Пульс: %s дисциплин (%s новых, %s пропущено), КМ: %s новых, %s обновлено, оценок изменилось: %s",
             len(data.subjects), new_subjects, skipped, new_kms, updated_kms, len(changed))
    return {"subjects": len(data.subjects), "new_subjects": new_subjects, "kms": new_kms,
            "updated_kms": updated_kms, "changes": len(changed), "sent": sent}


def notify(db: Session, uid: int, changed: list[tuple[Km, float | None]], send=push.send) -> int:
    """Push об изменении оценки; пауза уведомлений действует и сюда."""
    prefs = db.get(NotifPrefs, uid)
    if prefs and prefs.mute_until and prefs.mute_until > utcnow():
        return 0
    subs = db.scalars(select(PushSub).where(PushSub.user_id == uid)).all()
    if not subs:
        return 0

    def line(km: Km, old: float | None) -> str:
        subject = db.get(Subject, km.subject_id)
        name = subject.name if subject else "Дисциплина"
        if old is None:
            return f"«{km.title}» по {name}: {_pts(km.got)}/{_pts(km.max_points)} б"
        return f"«{km.title}» по {name}: {_pts(old)} → {_pts(km.got)} б"

    if len(changed) == 1:
        km, old = changed[0]
        if old is None:
            body = line(km, None)
            if km.grader:
                body += f", проверил {short_grader(km.grader)}"
            return send(db, subs, "Вам оценили работу", body, tag=f"pulse-{km.id}")
        return send(db, subs, "Балл изменился", line(km, old), tag=f"pulse-{km.id}")
    lines = [f"· {line(km, old)}" for km, old in changed[:3]]
    extra = len(changed) - len(lines)
    body = "\n".join(lines) + (f"\nи ещё {extra}" if extra > 0 else "")
    return send(db, subs, "Изменения в Пульсе", body, tag=f"pulse-{len(changed)}")


async def sync_account(db: Session, account: PulseAccount, *, send=push.send) -> dict:
    """Ручная синхронизация из приложения."""
    if not _lock.acquire(blocking=False):
        raise pulse.PulseError("Синхронизация уже идёт, подожди немного")
    try:
        try:
            data = await pulse.fetch(db, account)
        except pulse.PulseError as e:
            account.message = str(e)[:500]
            if pulse.is_auth_error(str(e)):
                account.status = "error"  # поможет только новый вход
            db.commit()
            raise
        except Exception as e:
            log.exception("Пульс: сбой ручной синхронизации")
            raise pulse.PulseError("Не удалось связаться с Пульсом, попробуй позже") from e
        return apply(db, account, data, send=send)
    finally:
        _lock.release()


def tick(now=None) -> int:
    """Фоновая синхронизация: каждому аккаунту не чаще, чем он разрешил."""
    if not _lock.acquire(blocking=False):
        return 0
    try:
        now = now or utcnow()
        with SessionLocal() as db:
            accounts = db.scalars(
                select(PulseAccount).where(PulseAccount.auto, PulseAccount.status == "ok",
                                            PulseAccount.session != "")
            ).all()
            due = [a.user_id for a in accounts
                   if not a.last_sync or now - a.last_sync >= timedelta(minutes=a.every_min)]
        sent = 0
        for uid in due:
            with SessionLocal() as db:
                account = db.get(PulseAccount, uid)
                if not account:
                    continue
                try:
                    res = apply(db, account, asyncio.run(pulse.fetch(db, account)))
                    sent += res["sent"]
                except pulse.PulseError as e:
                    log.info("Пульс (%s): %s", account.login, e)
                    account.message = str(e)[:500]
                    if pulse.is_auth_error(str(e)):
                        account.status = "error"  # сессия умерла, автосинхронизация встанет
                    else:
                        # временный сбой: повторим через 5 минут, а не через час
                        account.last_sync = now - timedelta(minutes=max(account.every_min - 5, 0))
                    db.commit()
                except Exception:
                    log.exception("Пульс (%s): сбой синхронизации", account.login)
                    account.last_sync = now - timedelta(minutes=max(account.every_min - 5, 0))
                    db.commit()
        return sent
    finally:
        _lock.release()
