from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.models.models import BookingStatus, UserRole


def check_password(value: str) -> str:
    if len(value.encode()) > 72:  # the most bcrypt can hash
        raise ValueError("Password must be 72 bytes or fewer")
    return value


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = Field(min_length=1, max_length=100)
    # Admin is left out on purpose: nobody can sign up as an admin.
    role: Literal["CLIENT", "DEALER"] = "CLIENT"

    _password = field_validator("password")(check_password)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=20)
    location: Optional[str] = Field(default=None, max_length=100)


class UserPublic(BaseModel):
    """What other people can see about a car owner."""
    model_config = ConfigDict(from_attributes=True)

    full_name: Optional[str] = None


class UserInDB(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    role: UserRole


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CarCreate(BaseModel):
    make: str = Field(min_length=1, max_length=50)
    model: str = Field(min_length=1, max_length=50)
    year: int = Field(ge=1950, le=2100)
    car_type: str = Field(min_length=1, max_length=30)
    seaters: int = Field(ge=1, le=20)
    price_per_day: float = Field(gt=0, le=1_000_000)
    location: str = Field(min_length=1, max_length=100)
    photo: Optional[str] = Field(default=None, max_length=1000)
    features: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = Field(default=None, max_length=2000)
    availability_status: bool = True


class CarUpdate(BaseModel):
    price_per_day: float = Field(default=None, gt=0, le=1_000_000)
    location: str = Field(default=None, min_length=1, max_length=100)
    features: Optional[str] = Field(default=None, max_length=300)
    description: Optional[str] = Field(default=None, max_length=2000)
    availability_status: bool = None


class CarInDB(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    owner: Optional[UserPublic] = None
    name: Optional[str] = None
    make: Optional[str] = None
    model: Optional[str] = None
    year: Optional[int] = None
    car_type: Optional[str] = None
    seaters: Optional[int] = None
    price_per_day: float
    location: str
    photo: Optional[str] = None
    features: Optional[str] = None
    description: Optional[str] = None
    availability_status: bool


class DateRange(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    start_date: date
    end_date: date

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def drop_time(cls, value):
        return value.date() if isinstance(value, datetime) else value


class BookingCreate(DateRange):
    car_id: int

    @model_validator(mode="after")
    def check_order(self):
        if self.end_date < self.start_date:
            raise ValueError("The end date must not be before the start date")
        if (self.end_date - self.start_date).days >= 90:
            raise ValueError("A booking can be 90 days at most")
        return self


class BookingInDB(DateRange):
    id: int
    car_id: int
    total_price: float
    status: BookingStatus
    car: Optional[CarInDB] = None
