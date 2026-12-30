"""Creates the tables, and adds sample data when the database has no cars yet."""

from sqlalchemy import select

from app.core.security import get_password_hash
from app.db.session import Base, SessionLocal, engine
from app.models.models import Car, User, UserRole

DEMO_PASSWORD = "demo1234"
DEMO_USERS = [
    ("owner@carhive.demo", "Demo Owner", UserRole.DEALER),
    ("renter@carhive.demo", "Demo Renter", UserRole.CLIENT),
]

# make, model, year, type, seats, price per day, city, photo, features
DEMO_CARS = [
    ("Volkswagen", "Polo", 2019, "Hatchback", 5, 1800, "Hyderabad", "polo", "Manual, Petrol, Bluetooth"),
    ("Honda", "CR-V", 2018, "SUV", 5, 3500, "Bangalore", "crv", "Automatic, Petrol, Reverse camera"),
    ("Toyota", "Camry", 2020, "Sedan", 5, 4200, "Delhi", "camry", "Automatic, Hybrid, Cruise control"),
    ("Tesla", "Model 3", 2021, "Electric", 5, 6500, "Mumbai", "model3", "Automatic, Electric, Glass roof"),
    ("Fiat", "500", 2017, "Hatchback", 4, 1500, "Pune", "fiat500", "Manual, Petrol, Easy to park"),
    ("Ford", "Expedition", 2019, "SUV", 8, 5800, "Hyderabad", "expedition", "Automatic, Petrol, Three rows"),
    ("BMW", "M5", 2020, "Luxury", 5, 12000, "Mumbai", "m5", "Automatic, Petrol, Leather seats"),
    ("Ford", "Mustang", 2018, "Luxury", 4, 9500, "Chennai", "mustang", "Automatic, Petrol, Sport mode"),
]


async def create_tables() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_demo_data() -> None:
    async with SessionLocal() as db:
        if await db.scalar(select(Car.id).limit(1)):
            return

        owner = None
        for email, name, role in DEMO_USERS:
            user = await db.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(
                    email=email, full_name=name, role=role,
                    hashed_password=get_password_hash(DEMO_PASSWORD),
                )
                db.add(user)
            owner = owner or user
        await db.flush()

        db.add_all(
            Car(
                make=make, model=model, year=year, name=f"{make} {model}", car_type=car_type,
                seaters=seats, price_per_day=price, location=city, photo=f"images/{photo}.jpg",
                features=features, owner_id=owner.id,
            )
            for make, model, year, car_type, seats, price, city, photo, features in DEMO_CARS
        )
        await db.commit()
