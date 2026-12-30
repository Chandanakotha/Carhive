from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.bookings import load_own_booking
from app.core.dependencies import get_current_user
from app.db.session import get_db
from app.models.models import BookingStatus, User
from app.schemas.schemas import BookingInDB
from app.services.payment_service import payment_service

router = APIRouter()


@router.post("/{booking_id}/pay", response_model=BookingInDB)
async def pay(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    booking = await load_own_booking(db, booking_id, user)
    if booking.status != BookingStatus.PENDING:
        raise HTTPException(status_code=400, detail="This booking is not waiting for payment")
    if not await payment_service.charge(booking.total_price):
        raise HTTPException(status_code=402, detail="The payment failed")
    booking.status = BookingStatus.CONFIRMED
    await db.commit()
    return booking
