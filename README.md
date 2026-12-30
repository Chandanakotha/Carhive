# CarHive

A full-stack car rental platform. Owners list their cars; customers search, book and manage their trips.

**[Open the live site](https://carhivee.netlify.app/)** and choose "Continue as a demo renter" or "Continue as a demo car owner". No sign-up needed.

![Home page](docs/home.jpg)

## What it does

- **Search** by city, type, seats and price
- **Book** by date, with the total price worked out before you confirm
- **No double bookings**, even when two people book at the same moment
- **Owner area** to add cars, change prices, pause a listing or delete it
- **Demo mode**: when the server is offline, the site says so and runs on sample data in the browser

![Car page](docs/car.jpg)

## Built with

| Part | Tools |
| --- | --- |
| API | Python, FastAPI, async SQLAlchemy, Pydantic |
| Database | PostgreSQL (SQLite for local development) |
| Security | JWT login, bcrypt password hashing, role checks |
| Website | HTML, CSS and JavaScript modules, with no framework |
| Quality | Pytest, GitHub Actions, Docker |

## How double bookings are prevented

Two date ranges overlap when each one starts before the other one ends. The API checks this before saving a booking.

A check alone is not enough: two requests can both pass it before either one is saved. So the API first locks the car's row in PostgreSQL (`SELECT ... FOR UPDATE`). The second request waits, then sees the first booking and gets a `409 Conflict`.

A test sends five bookings for the same dates at once and expects exactly one to succeed. See [`bookings.py`](backend/app/api/v1/bookings.py) and [`test_bookings.py`](backend/tests/test_bookings.py).

## Who can do what

| Action | Visitor | Renter | Owner | Admin |
| --- | :-: | :-: | :-: | :-: |
| Search and view cars | ✓ | ✓ | ✓ | ✓ |
| Book, pay and cancel own bookings | | ✓ | ✓ | ✓ |
| Add cars, edit own cars | | | ✓ | ✓ |
| Edit any car | | | | ✓ |

Nobody can sign up as an admin.

## Run it on your computer

You need Python 3.11 or newer. No database setup is needed: it uses a local SQLite file with sample cars.

```bash
git clone https://github.com/Chandanakotha/Carhive.git
cd Carhive/backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

In a second terminal, from the `carhive` folder:

```bash
python -m http.server 5500 --directory frontend
```

Open http://localhost:5500. The API documentation is at http://localhost:8000/docs.

**With PostgreSQL:** run `docker compose up` instead of the first block.

**Tests:** run `pytest` inside `backend`.

## Project structure

```text
backend/
  app/api/v1/     auth, cars, bookings, payments
  app/core/       settings, passwords and tokens, permission checks
  app/db/         connection, tables, sample data
  tests/
frontend/
  js/api.js       every request goes through here
  js/demo.js      the demo mode
docs/deployment.md
```

## Limits

- Payment is simulated. No card is asked for and no money moves.
- A booking that is never paid keeps its dates until it is cancelled.
- Car photos are linked, not uploaded.

Car photos are from [Unsplash](https://unsplash.com).

## Author

**Chandana Kotha** | [Portfolio](https://chandanakotha.vercel.app)
