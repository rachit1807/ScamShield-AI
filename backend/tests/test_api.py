import io
import socket

from PIL import Image

from app.db import Session
from app.models import Feedback, Scan, User
from sqlalchemy import func, select

SCAM = "Dear Riya Sharma, SBI account blocked today. Update KYC and send your OTP now to +91 98765 43210."
PASSWORD = "Long-passphrase-123"


def register(client, email="reader@example.com"):
    result = client.post(
        "/api/auth/register",
        json={"name": "Test Reader", "email": email, "password": PASSWORD},
    )
    assert result.status_code == 201, result.text
    return result.json()


def auth(data):
    return {"Authorization": f"Bearer {data['access_token']}"}


def scan(client, headers=None):
    result = client.post(
        "/api/analyze/message", json={"text": SCAM, "language": "hi"}, headers=headers
    )
    assert result.status_code == 200, result.text
    return result.json()


def test_guest_has_no_history_and_signed_feedback(client):
    result = scan(client)
    assert result["scan_id"] is None
    assert result["language"] == "hi"
    with Session() as database:
        assert database.scalar(select(func.count()).select_from(Scan)) == 0
    assert client.get("/api/history").status_code == 401
    assert (
        client.post(
            "/api/feedback",
            json={"token": result["token"], "text": "changed", "correct": False},
        ).status_code
        == 403
    )
    payload = {"token": result["token"], "text": SCAM, "correct": False}
    assert client.post("/api/feedback", json=payload).status_code == 204
    assert (
        client.post("/api/feedback", json={**payload, "correct": True}).status_code
        == 204
    )
    with Session() as database:
        row = database.scalar(select(Feedback))
        assert row.correct is True
        assert "98765" not in row.text


def test_auth_history_dashboard_and_delete(client):
    first = register(client)
    account = auth(first)
    other = auth(register(client, "other@example.com"))
    result = scan(client, account)
    scan_id = result["scan_id"]
    assert (
        client.get("/api/history?q=OTP&verdict=Dangerous", headers=account).json()[
            "total"
        ]
        == 1
    )
    assert client.get("/api/history?q=%25", headers=account).json()["total"] == 0
    assert (
        client.get(
            "/api/history?start=1999-01-01&end=1999-12-31", headers=account
        ).json()["total"]
        == 0
    )
    assert client.get(f"/api/history/{scan_id}", headers=other).status_code == 404
    assert client.get("/api/dashboard", headers=account).json()["dangerous"] == 1
    exported = client.get("/api/history/export", headers=account)
    assert exported.status_code == 200 and "KYC" in exported.text
    assert client.delete(f"/api/history/{scan_id}", headers=account).status_code == 204
    assert client.get("/api/history", headers=account).json()["total"] == 0
    payload = {"refresh_token": first["refresh_token"]}
    renewed = client.post("/api/auth/refresh", json=payload)
    assert renewed.status_code == 200
    assert client.post("/api/auth/refresh", json=payload).status_code == 401
    assert (
        client.post(
            "/api/auth/logout", json={"refresh_token": renewed.json()["refresh_token"]}
        ).status_code
        == 204
    )
    assert client.get("/api/auth/profile", headers=account).status_code == 401


def test_moderation_and_votes(client):
    member = auth(register(client))
    admin_email = "moderator@example.com"
    register(client, admin_email)
    with Session() as database:
        admin = database.scalar(select(User).where(User.email == admin_email))
        admin.admin = True
        database.commit()
    moderator = auth(
        client.post(
            "/api/auth/login", json={"email": admin_email, "password": PASSWORD}
        ).json()
    )
    result = scan(client, member)
    payload = {"token": result["token"], "text": result["text"]}
    assert client.get("/api/admin/stats", headers=member).status_code == 403
    report = client.post("/api/community/reports", headers=member, json=payload)
    assert report.status_code == 201, report.text
    assert (
        client.post("/api/community/reports", headers=member, json=payload).status_code
        == 409
    )
    row = report.json()
    assert "Riya" not in row["text"]
    assert not client.get("/api/community/trending").json()["items"]
    assert (
        client.patch(
            f"/api/admin/reports/{row['id']}",
            json={"status": "approved"},
            headers=moderator,
        ).status_code
        == 200
    )
    assert client.get("/api/community/trending").json()["total"] == 1
    vote = f"/api/community/trending/{row['pattern']}/vote"
    assert client.post(vote, headers=member).status_code == 204
    assert client.post(vote, headers=member).status_code == 204
    assert client.get("/api/community/trending").json()["items"][0]["votes"] == 1
    assert (
        client.post(
            f"/api/admin/scans/{result['scan_id']}/wrong", headers=moderator
        ).status_code
        == 204
    )
    data = client.get("/api/admin/feedback/export", headers=moderator)
    assert data.status_code == 200 and "Dangerous,False,True" in data.text


def test_offline_url_and_quiz(client, monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("Submitted URLs must not be resolved")

    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    result = client.post("/api/analyze/url", json={"url": "http://sbi-kyc-update.xyz"})
    assert result.status_code == 200 and result.json()["score"] > 65
    assert (
        client.post("/api/analyze/url", json={"url": "javascript:alert(1)"}).status_code
        == 422
    )
    quiz = client.get("/api/quiz").json()
    assert "answer" not in quiz[0]
    assert client.post(f"/api/quiz/{quiz[0]['id']}/answer?choice=1").json()["correct"]


def test_upload_validation_and_ocr_pipeline(client, monkeypatch):
    payload = {"file": ("x.png", b"invalid", "image/png")}
    assert client.post("/api/analyze/screenshot", files=payload).status_code == 415
    assert (
        client.post(
            "/api/analyze/screenshot", files={"file": ("x.txt", b"hello", "text/plain")}
        ).status_code
        == 415
    )
    assert (
        client.post(
            "/api/analyze/screenshot",
            files={"file": ("x.png", b"0" * (5 * 1024 * 1024 + 1), "image/png")},
        ).status_code
        == 413
    )
    monkeypatch.setattr("app.routers.scans.extract", lambda data: SCAM)
    buffer = io.BytesIO()
    Image.new("RGB", (100, 100), "white").save(buffer, "PNG")
    result = client.post(
        "/api/analyze/screenshot",
        files={"file": ("screen.png", buffer.getvalue(), "image/png")},
    )
    assert result.status_code == 200 and result.json()["text"] == SCAM


def test_rate_limit_and_cors(client):
    for _ in range(8):
        assert client.post("/api/analyze/screenshot").status_code == 422
    assert client.post("/api/analyze/screenshot").status_code == 429
    response = client.options(
        "/api/analyze/message",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_history_revision_rechecks_ownership_and_invalidates_feedback(client):
    account = auth(register(client))
    outsider = auth(register(client, "outsider@example.com"))
    original = scan(client, account)
    path = f"/api/history/{original['scan_id']}"
    new_text = {"text": "The reading room opens at ten."}
    assert client.patch(path, json=new_text, headers=outsider).status_code == 404
    updated = client.patch(path, json=new_text, headers=account)
    assert updated.status_code == 200
    assert updated.json()["verdict"] == "Safe"
    assert client.get("/api/history", headers=account).json()["total"] == 1
    assert (
        client.post(
            "/api/feedback",
            json={"token": original["token"], "text": SCAM, "correct": True},
            headers=account,
        ).status_code
        == 409
    )
