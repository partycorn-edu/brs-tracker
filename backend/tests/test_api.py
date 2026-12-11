import os
import tempfile

os.environ["SCHEDULER"] = "false"
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_flow():
    with TestClient(app) as c:
        assert c.get("/api/data").status_code == 401
        assert c.post("/api/auth/register", json={"login": "user1", "password": "1234"}).status_code == 200
        s = c.post("/api/subjects", json={"name": "Физика"}).json()
        assert s["att"] == 20
        km = c.post("/api/kms", json={"subject_id": s["id"], "title": "КМ 1", "max_points": 10,
                                      "window_start": "2026-11-20", "window_end": "2026-11-25"}).json()
        t = c.post("/api/tasks", json={"subject_id": s["id"], "km_id": km["id"], "title": "Сделать"}).json()
        assert t["created_at"] and t["done"] is False
        assert c.put("/api/kms/order", json={"ids": [km["id"]]}).status_code == 200
        assert c.put(f"/api/tasks/{t['id']}", json={**t, "done": True}).json()["done"] is True
        d = c.get("/api/data").json()
        assert len(d["subjects"]) == len(d["kms"]) == len(d["tasks"]) == 1
        c.delete(f"/api/kms/{km['id']}")
        assert c.get("/api/data").json()["tasks"][0]["km_id"] is None
        c.delete(f"/api/subjects/{s['id']}")
        d = c.get("/api/data").json()
        assert d["subjects"] == d["kms"] == d["tasks"] == []
        c.post("/api/auth/logout")
        assert c.get("/api/data").status_code == 401


def test_password_admin_seen():
    with TestClient(app) as c:
        me = c.post("/api/auth/register", json={"login": "Vasya", "password": "1234"}).json()
        assert me == {"login": "vasya", "admin": False, "owner": False, "seen_version": "", "party": None}
        assert c.post("/api/auth/seen", json={"version": "v1"}).status_code == 200
        assert c.get("/api/auth/me").json()["seen_version"] == "v1"
        assert c.post("/api/auth/password", json={"old": "bad", "new": "5678"}).status_code == 400
        assert c.post("/api/auth/password", json={"old": "1234", "new": "5678"}).status_code == 200
        assert c.get("/api/admin/users").status_code == 403
        uid = c.get("/api/auth/me").json()
        c.post("/api/auth/logout")
        assert c.post("/api/auth/login", json={"login": "vasya", "password": "5678"}).status_code == 200
        c.post("/api/auth/logout")
        # админ выдаёт временный пароль
        assert c.post("/api/auth/register", json={"login": "admin", "password": "adm1"}).json()["admin"] is True
        users = c.get("/api/admin/users").json()
        vid = next(u["id"] for u in users if u["login"] == "vasya")
        r = c.post(f"/api/admin/users/{vid}/reset").json()
        assert len(r["password"]) == 8
        c.post("/api/auth/logout")
        assert c.post("/api/auth/login", json={"login": "vasya", "password": "5678"}).status_code == 401
        assert c.post("/api/auth/login", json={"login": "vasya", "password": r["password"]}).status_code == 200
        k = c.post("/api/subjects", json={"name": "Х"}).json()
        km = c.post("/api/kms", json={"subject_id": k["id"], "title": "Курсовая"}).json()
        assert km["prep"] == "auto" and km["prep_eff"] == "big"
