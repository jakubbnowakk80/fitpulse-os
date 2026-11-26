from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Gym(Base):
    __tablename__ = "silownia"

    id_silowni: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nazwa: Mapped[str] = mapped_column(String(100), nullable=False)
    adres: Mapped[str] = mapped_column(String(150), nullable=False)
    miasto: Mapped[str] = mapped_column(String(80), nullable=False, index=True)


class GroupClass(Base):
    __tablename__ = "zajecia_grupowe"

    id_zajec: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nazwa: Mapped[str] = mapped_column(String(100), nullable=False)
    opis: Mapped[str | None] = mapped_column(Text, nullable=True)
    domyslny_limit_miejsc: Mapped[int] = mapped_column(Integer, nullable=False, default=15)


class ClassSchedule(Base):
    __tablename__ = "harmonogram_zajec"

    id_harmonogramu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_zajec: Mapped[int] = mapped_column(ForeignKey("zajecia_grupowe.id_zajec"), nullable=False)
    id_trenera: Mapped[int] = mapped_column(Integer, nullable=False)  # referencja logiczna do membership_db
    id_silowni: Mapped[int] = mapped_column(ForeignKey("silownia.id_silowni"), nullable=False)
    data_rozpoczecia: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    data_zakonczenia: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    limit_miejsc: Mapped[int] = mapped_column(Integer, nullable=False)
    zajete_miejsca: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    zajecia: Mapped["GroupClass"] = relationship()
    silownia: Mapped["Gym"] = relationship()
    rezerwacje: Mapped[list["ClassBooking"]] = relationship(back_populates="harmonogram")


class ClassBooking(Base):
    __tablename__ = "rezerwacja_zajec"
    __table_args__ = (
        UniqueConstraint("id_harmonogramu", "id_klienta", name="uq_booking_schedule_client"),
    )

    id_rezerwacji: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_harmonogramu: Mapped[int] = mapped_column(
        ForeignKey("harmonogram_zajec.id_harmonogramu", ondelete="CASCADE"), nullable=False
    )
    id_klienta: Mapped[int] = mapped_column(Integer, nullable=False, index=True)  # referencja logiczna
    data_rezerwacji: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="POTWIERDZONA")

    harmonogram: Mapped["ClassSchedule"] = relationship(back_populates="rezerwacje")


class PersonalSession(Base):
    __tablename__ = "sesja_indywidualna"

    id_sesji: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_trenera: Mapped[int] = mapped_column(Integer, nullable=False)
    id_klienta: Mapped[int] = mapped_column(Integer, nullable=False)
    id_silowni: Mapped[int] = mapped_column(ForeignKey("silownia.id_silowni"), nullable=False)
    data_rozpoczecia: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    data_zakonczenia: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ZAPLANOWANA")
