import os
import tempfile

# Set before the app is imported, so the tests never touch a real database.
# TEST_DATABASE_URI can name an empty PostgreSQL database; GitHub Actions uses this.
_folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["SQLALCHEMY_DATABASE_URI"] = (
    os.environ.get("TEST_DATABASE_URI") or f"sqlite+aiosqlite:///{_folder.name}/test.db"
)
os.environ["DB_SSL"] = "false"
os.environ["SECRET_KEY"] = "only-for-tests-only-for-tests-only-for-tests"
os.environ["SEED_DEMO_DATA"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.main import app

API = "/api/v1"


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def login(client):
    def _login(email, password="demo1234"):
        res = client.post(f"{API}/auth/login", data={"username": email, "password": password})
        assert res.status_code == 200, res.text
        return {"Authorization": f"Bearer {res.json()['access_token']}"}
    return _login


@pytest.fixture(scope="session")
def owner(login):
    return login("owner@carhive.demo")


@pytest.fixture(scope="session")
def renter(login):
    return login("renter@carhive.demo")


@pytest.fixture(scope="session")
def other_owner(client, login):
    client.post(f"{API}/auth/register", json={
        "email": "other@example.com", "password": "password1", "full_name": "Other", "role": "DEALER"})
    return login("other@example.com", "password1")


@pytest.fixture
def car(client, owner):
    """A fresh car with no bookings, at 1000 a day."""
    res = client.post(f"{API}/cars/", headers=owner, json={
        "make": "Test", "model": "Car", "year": 2022, "car_type": "Sedan", "seaters": 5,
        "price_per_day": 1000, "location": "Goa"})
    assert res.status_code == 201, res.text
    return res.json()
