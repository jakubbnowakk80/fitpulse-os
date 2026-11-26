from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers import notifications
from app.core.database import Base, engine
from app.messaging.consumer import event_consumer

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    event_consumer.start()
    yield
    await event_consumer.stop()


app = FastAPI(
    title="FitPulse OS — Notification Service (EDA)",
    version="1.0.0",
    description="Asynchroniczny konsument zdarzeń RabbitMQ (membership.*, booking.*) z obsługą DLQ.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(notifications.router)


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "service": "notification-service"}
