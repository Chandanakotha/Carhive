import pytest

from tests.conftest import API


def register(client, **changes):
    body = {"email": "new@example.com", "password": "password1", "full_name": "New", **changes}
    return client.post(f"{API}/auth/register", json=body)


def test_register_login_and_read_profile(client, login):
    res = register(client)
    assert res.status_code == 201
    assert res.json()["role"] == "CLIENT"
    assert "password" not in res.text
    assert client.get(f"{API}/auth/me", headers=login("new@example.com", "password1")).json()["full_name"] == "New"


def test_email_can_be_used_once_in_any_case(client):
    register(client, email="same@example.com")
    assert register(client, email="SAME@example.com").status_code == 400


@pytest.mark.parametrize("changes", [
    {"role": "ADMIN"}, {"password": "short"}, {"email": "not-an-email"}, {"password": "x" * 73}])
def test_bad_sign_ups_are_refused(client, changes):
    assert register(client, **{"email": "bad@example.com", **changes}).status_code == 422


def test_wrong_password(client):
    res = client.post(f"{API}/auth/login", data={"username": "renter@carhive.demo", "password": "wrong"})
    assert res.status_code == 401


def test_user_cannot_make_themselves_admin(client, renter):
    client.put(f"{API}/auth/me", headers=renter, json={"role": "ADMIN", "location": "Pune"})
    me = client.get(f"{API}/auth/me", headers=renter).json()
    assert me["role"] == "CLIENT"
    assert me["location"] == "Pune"


def test_fake_token(client):
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Bearer fake"}).status_code == 401
