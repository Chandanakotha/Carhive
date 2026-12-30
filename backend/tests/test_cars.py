import pytest

from tests.conftest import API


def test_filters(client):
    suvs = client.get(f"{API}/cars/", params={"car_type": "SUV", "seaters": 7}).json()
    assert [car["name"] for car in suvs] == ["Ford Expedition"]
    cheap = client.get(f"{API}/cars/", params={"location": "hyderabad", "max_price": 2000}).json()
    assert [car["name"] for car in cheap] == ["Volkswagen Polo"]


def test_public_list_hides_owner_contact_details(client):
    assert set(client.get(f"{API}/cars/").json()[0]["owner"]) == {"full_name"}


def test_only_owners_can_add_cars(client, renter):
    assert client.post(f"{API}/cars/", headers=renter, json={}).status_code == 403
    assert client.post(f"{API}/cars/", json={}).status_code == 401


def test_owner_can_edit_and_delete(client, owner, car):
    url = f"{API}/cars/{car['id']}"
    assert client.put(url, headers=owner, json={"price_per_day": 1500}).json()["price_per_day"] == 1500
    assert client.delete(url, headers=owner).status_code == 204
    assert client.get(url).status_code == 404


def test_other_people_cannot_edit_or_delete(client, renter, other_owner, car):
    url = f"{API}/cars/{car['id']}"
    for headers, code in ((None, 401), (renter, 403), (other_owner, 403)):
        assert client.put(url, headers=headers, json={"price_per_day": 1}).status_code == code
        assert client.delete(url, headers=headers).status_code == code


@pytest.mark.parametrize("change", [{"price_per_day": 0}, {"price_per_day": None}, {"location": ""}])
def test_bad_edits_are_refused(client, owner, car, change):
    assert client.put(f"{API}/cars/{car['id']}", headers=owner, json=change).status_code == 422
