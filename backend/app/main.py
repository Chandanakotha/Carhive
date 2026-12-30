from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import auth, bookings, cars, payments
from app.core.config import settings
from app.db.init_db import create_tables, seed_demo_data
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    if settings.SEED_DEMO_DATA:
        await seed_demo_data()
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="REST API for CarHive, a car rental platform.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

for name, module in {"auth": auth, "cars": cars, "bookings": bookings, "payments": payments}.items():
    app.include_router(module.router, prefix=f"{settings.API_V1_STR}/{name}", tags=[name.title()])


@app.get("/")
async def root():
    return {"name": settings.PROJECT_NAME, "status": "running", "docs": "/docs"}
