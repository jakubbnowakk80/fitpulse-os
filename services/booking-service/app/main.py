from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import bookings, schedule
from app.core.database import AsyncSessionLocal, Base, engine
from app.core.seed import seed_initial_data
from app.integration.publisher import event_publisher

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await seed_initial_data(db)
    await event_publisher.connect()
    yield
    await event_publisher.close()


app = FastAPI(
    title="FitPulse OS — Booking & Training Service",
    version="1.0.0",
    description="Mikroserwis zarządzania klubami, grafikiem zajęć grupowych oraz atomową rezerwacją miejsc.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(schedule.router)
app.include_router(bookings.router)


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "service": "booking-service"}
