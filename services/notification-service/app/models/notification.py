from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Notification(Base):
    __tablename__ = "powiadomienie"

    id_powiadomienia: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_uzytkownika: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # referencja logiczna
    typ_zdarzenia: Mapped[str] = mapped_column(String(60), nullable=False)
    tresc: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="WYSLANE")
    data_utworzenia: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
