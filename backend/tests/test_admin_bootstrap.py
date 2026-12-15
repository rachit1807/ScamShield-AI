import pytest

from app.admin_cli import provision_moderator


def test_moderator_bootstrap_can_repeat_but_wont_promote_a_member(client):
    email = "moderator@example.com"
    password = "test-only-moderator-123"
    provision_moderator(email, password)
    provision_moderator(email, password)
    credentials = {"email": email, "password": password}
    result = client.post("/api/auth/login", json=credentials)
    assert result.status_code == 200
    assert result.json()["user"]["admin"] is True

    member = {**credentials, "email": "ordinary-member@example.com"}
    response = client.post("/api/auth/register", json={**member, "name": "Member"})
    assert response.status_code == 201
    with pytest.raises(ValueError, match="different account"):
        provision_moderator(member["email"], password)
    response = client.post("/api/auth/login", json=member)
    assert response.status_code == 200
    assert response.json()["user"]["admin"] is False
