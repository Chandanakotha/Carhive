from datetime import date, datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.models import Booking, BookingStatus, Car, User, UserRole
from app.schemas.schemas import BookingCreate, BookingInDB

router = APIRouter()


def midnight(day: date) -> datetime:
    return datetime.combine(day, time.min)


async def is_free(db: AsyncSession, car_id: int, start: datetime, end: datetime) -> bool:
    """Two date ranges overlap when each one starts before the other one ends."""
    clash = await db.scalar(
        select(Booking.id).where(
            Booking.car_id == car_id,
            Booking.status != BookingStatus.CANCELLED,
            Booking.start_date <= end,
            Booking.end_date >= start,
        ).limit(1)
    )
    return clash is None


async def load_own_booking(db: AsyncSession, booking_id: int, user: User) -> Booking:
    booking = await db.scalar(
        select(Booking)
        .where(Booking.id == booking_id)
        .options(selectinload(Booking.car).selectinload(Car.owner))
        .with_for_update(of=Booking)
    )
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.customer_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="This is not your booking")
    return booking


@router.post("/", response_model=BookingInDB, status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking_in: BookingCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # A day behind UTC, so "today" is accepted in every time zone.
    if booking_in.start_date < datetime.now(timezone.utc).date() - timedelta(days=1):
        raise HTTPException(status_code=400, detail="The start date is in the past")

    # Lock the car row until we commit. If two people book the same car at the same
    # moment, the second one waits here, then sees the first booking and is refused.
    # (PostgreSQL only; SQLite, used for local development, ignores the lock.)
    car = await db.scalar(
        select(Car)
        .where(Car.id == booking_in.car_id)
        .options(selectinload(Car.owner))
        .with_for_update(of=Car)
    )
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")
    if car.owner_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot book your own car")
    if not car.availability_status:
        raise HTTPException(status_code=400, detail="This car is not available right now")

    start, end = midnight(booking_in.start_date), midnight(booking_in.end_date)
    if not await is_free(db, car.id, start, end):
        raise HTTPException(status_code=409, detail="Car is already booked for these dates")

    days = (end - start).days + 1  # the first and last day are both paid for
    booking = Booking(
        customer_id=user.id, car=car, start_date=start, end_date=end,
        total_price=days * car.price_per_day, status=BookingStatus.PENDING,
    )
    db.add(booking)
    await db.commit()
    return booking


@router.get("/my", response_model=list[BookingInDB])
async def list_my_bookings(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    query = (
        select(Booking)
        .where(Booking.customer_id == user.id)
        .options(selectinload(Booking.car).selectinload(Car.owner))
        .order_by(Booking.id.desc())
    )
    return (await db.scalars(query)).all()


@router.post("/{booking_id}/cancel", response_model=BookingInDB)
async def cancel_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    booking = await load_own_booking(db, booking_id, user)
    if booking.status not in (BookingStatus.PENDING, BookingStatus.CONFIRMED):
        raise HTTPException(status_code=400, detail="This booking cannot be cancelled")
    booking.status = BookingStatus.CANCELLED
    await db.commit()
    return booking
