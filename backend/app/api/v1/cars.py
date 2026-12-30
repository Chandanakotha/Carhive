from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.dependencies import get_current_dealer
from app.db.session import get_db
from app.models.models import Booking, BookingStatus, Car, User, UserRole
from app.schemas.schemas import CarCreate, CarInDB, CarUpdate, DateRange

router = APIRouter()

with_owner = selectinload(Car.owner)


async def load_car(db: AsyncSession, car_id: int) -> Car:
    car = await db.scalar(select(Car).where(Car.id == car_id).options(with_owner))
    if not car:
        raise HTTPException(status_code=404, detail="Car not found")
    return car


async def load_own_car(db: AsyncSession, car_id: int, user: User) -> Car:
    """A car can only be changed by its owner or an admin."""
    car = await load_car(db, car_id)
    if car.owner_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="This is not your car")
    return car


@router.get("/", response_model=list[CarInDB])
async def list_cars(
    db: AsyncSession = Depends(get_db),
    location: Optional[str] = None,
    car_type: Optional[str] = None,
    seaters: Optional[int] = Query(default=None, description="The least number of seats"),
    max_price: Optional[float] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
):
    query = select(Car).options(with_owner).order_by(Car.id)
    if location:
        query = query.where(Car.location.icontains(location, autoescape=True))
    if car_type:
        query = query.where(Car.car_type == car_type)
    if seaters is not None:
        query = query.where(Car.seaters >= seaters)
    if max_price is not None:
        query = query.where(Car.price_per_day <= max_price)
    return (await db.scalars(query.offset(skip).limit(limit))).all()


@router.get("/my", response_model=list[CarInDB])
async def list_my_cars(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_dealer)):
    query = select(Car).where(Car.owner_id == user.id).options(with_owner).order_by(Car.id)
    return (await db.scalars(query)).all()


@router.get("/{car_id}", response_model=CarInDB)
async def get_car(car_id: int, db: AsyncSession = Depends(get_db)):
    return await load_car(db, car_id)


@router.get("/{car_id}/booked-dates", response_model=list[DateRange])
async def get_booked_dates(car_id: int, db: AsyncSession = Depends(get_db)):
    """The dates that are already taken. Shows no personal details."""
    await load_car(db, car_id)
    query = (
        select(Booking)
        .where(Booking.car_id == car_id, Booking.status != BookingStatus.CANCELLED)
        .order_by(Booking.start_date)
    )
    return (await db.scalars(query)).all()


@router.post("/", response_model=CarInDB, status_code=status.HTTP_201_CREATED)
async def create_car(
    car_in: CarCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_dealer),
):
    car = Car(**car_in.model_dump(), name=f"{car_in.make} {car_in.model}", owner_id=user.id)
    db.add(car)
    await db.commit()
    return await load_car(db, car.id)


@router.put("/{car_id}", response_model=CarInDB)
async def update_car(
    car_id: int,
    car_in: CarUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_dealer),
):
    car = await load_own_car(db, car_id, user)
    for field, value in car_in.model_dump(exclude_unset=True).items():
        setattr(car, field, value)
    await db.commit()
    return car


@router.delete("/{car_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_car(
    car_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_dealer),
):
    car = await load_own_car(db, car_id, user)
    if await db.scalar(select(Booking.id).where(Booking.car_id == car_id).limit(1)):
        raise HTTPException(
            status_code=409,
            detail="This car has bookings. Mark it as unavailable instead of deleting it.",
        )
    await db.delete(car)
    await db.commit()
