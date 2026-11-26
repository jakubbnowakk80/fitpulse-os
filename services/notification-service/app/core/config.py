from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://fitpulse:fitpulse_pass@notification-db:5432/notification_db"
    RABBITMQ_URL: str = "amqp://fitpulse_mq:fitpulse_mq_pass@rabbitmq:5672/"
    RABBITMQ_EXCHANGE: str = "fitpulse.events"
    RABBITMQ_DLX: str = "fitpulse.dlx"
    RABBITMQ_QUEUE: str = "notifications.queue"
    RABBITMQ_DLQ: str = "notifications.dlq"
    JWT_SECRET_KEY: str = "fitpulse-super-secret-key-change-in-prod-2026"
    JWT_ALGORITHM: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()
