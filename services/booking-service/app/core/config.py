from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://fitpulse:fitpulse_pass@booking-db:5432/booking_db"
    MEMBERSHIP_SERVICE_URL: str = "http://membership-service:8001"
    RABBITMQ_URL: str = "amqp://fitpulse_mq:fitpulse_mq_pass@rabbitmq:5672/"
    RABBITMQ_EXCHANGE: str = "fitpulse.events"
    JWT_SECRET_KEY: str = "fitpulse-super-secret-key-change-in-prod-2026"
    JWT_ALGORITHM: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()
