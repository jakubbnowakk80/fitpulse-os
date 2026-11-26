from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://fitpulse:fitpulse_pass@membership-db:5432/membership_db"
    RABBITMQ_URL: str = "amqp://fitpulse_mq:fitpulse_mq_pass@rabbitmq:5672/"
    RABBITMQ_EXCHANGE: str = "fitpulse.events"
    JWT_SECRET_KEY: str = "fitpulse-super-secret-key-change-in-prod-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"


settings = Settings()
