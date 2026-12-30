import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest

from app.api.v1 import bookings
from app.api.v1.bookings import is_free
from app.db.session import is_postgres
from tests.conftest import API


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


def book(client, headers, car, start, end):
    return client.post(f"{API}/bookings/", headers=headers, json={
        "car_id": car["id"], "start_date": day(start), "end_date": day(end)})


def test_price_counts_first_and_last_day(client, renter, car):
    res = book(client, renter, car, 10, 12)
    assert res.status_code == 201
    assert res.json()["total_price"] == 3000
    assert res.json()["status"] == "PENDING"


# The car is taken from day 10 to day 15.
@pytest.mark.parametrize("start,end,code", [
    (8, 9, 201), (16, 18, 201),                                  # before, after
    (8, 10, 409), (15, 18, 409), (12, 13, 409), (8, 20, 409),    # start, end, inside, around
])
def test_overlapping_dates_are_refused(client, renter, car, start, end, code):
    assert book(client, renter, car, 10, 15).status_code == 201
    assert book(client, renter, car, start, end).status_code == code


def test_cancelled_dates_can_be_booked_again(client, renter, car):
    booking = book(client, renter, car, 10, 15).json()
    assert client.post(f"{API}/bookings/{booking['id']}/cancel", headers=renter).status_code == 200
    assert client.get(f"{API}/cars/{car['id']}/booked-dates").json() == []
    assert book(client, renter, car, 10, 15).status_code == 201


def test_pay_once(client, renter, car):
    url = f"{API}/payments/{book(client, renter, car, 10, 15).json()['id']}/pay"
    assert client.post(url, headers=renter).json()["status"] == "CONFIRMED"
    assert client.post(url, headers=renter).status_code == 400


def test_other_people_cannot_touch_a_booking(client, renter, other_owner, car):
    booking_id = book(client, renter, car, 10, 15).json()["id"]
    assert client.post(f"{API}/bookings/{booking_id}/cancel", headers=other_owner).status_code == 403
    assert client.post(f"{API}/payments/{booking_id}/pay", headers=other_owner).status_code == 403


def test_bookings_that_make_no_sense(client, renter, owner, car):
    assert book(client, renter, car, -5, 2).status_code == 400    # in the past
    assert book(client, renter, car, 5, 2).status_code == 422     # ends before it starts
    assert book(client, renter, car, 1, 200).status_code == 422   # too long
    assert book(client, owner, car, 1, 2).status_code == 400      # their own car
    assert book(client, None, car, 1, 2).status_code == 401       # not logged in


def test_unavailable_car(client, renter, owner, car):
    client.put(f"{API}/cars/{car['id']}", headers=owner, json={"availability_status": False})
    assert book(client, renter, car, 1, 2).status_code == 400


def test_car_with_bookings_cannot_be_deleted(client, renter, owner, car):
    book(client, renter, car, 10, 15)
    assert client.delete(f"{API}/cars/{car['id']}", headers=owner).status_code == 409


@pytest.mark.skipif(not is_postgres, reason="SQLite has no row locks")
def test_only_one_of_many_simultaneous_bookings_wins(client, renter, car, monkeypatch):
    # Pause after the date check, so without the lock every request would pass it.
    async def slow_check(*args):
        free = await is_free(*args)
        await asyncio.sleep(0.2)
        return free

    monkeypatch.setattr(bookings, "is_free", slow_check)
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda _: book(client, renter, car, 10, 15).status_code, range(5)))
    assert sorted(codes) == [201] + [409] * 4
