from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "uzytkownik"

    id_uzytkownika: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    imie: Mapped[str] = mapped_column(String(80), nullable=False)
    nazwisko: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    haslo_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rola: Mapped[str] = mapped_column(String(20), nullable=False)  # KLIENT, TRENER, PRACOWNIK, ADMIN
    utworzono: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    klient: Mapped["Client | None"] = relationship(back_populates="uzytkownik", uselist=False)
    pracownik: Mapped["Employee | None"] = relationship(back_populates="uzytkownik", uselist=False)
    trener: Mapped["Trainer | None"] = relationship(back_populates="uzytkownik", uselist=False)


class Client(Base):
    __tablename__ = "klient"

    id_klienta: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_uzytkownika: Mapped[int] = mapped_column(
        ForeignKey("uzytkownik.id_uzytkownika", ondelete="CASCADE"), unique=True, nullable=False
    )
    data_rejestracji: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)

    uzytkownik: Mapped["User"] = relationship(back_populates="klient")
    karnety: Mapped[list["ClientMembership"]] = relationship(back_populates="klient")


class Employee(Base):
    __tablename__ = "pracownik"

    id_pracownika: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_uzytkownika: Mapped[int] = mapped_column(
        ForeignKey("uzytkownik.id_uzytkownika", ondelete="CASCADE"), unique=True, nullable=False
    )
    id_silowni: Mapped[int | None] = mapped_column(Integer, nullable=True)  # referencja logiczna do booking_db
    stanowisko: Mapped[str] = mapped_column(String(60), nullable=False)

    uzytkownik: Mapped["User"] = relationship(back_populates="pracownik")


class Trainer(Base):
    __tablename__ = "trener"

    id_trenera: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_uzytkownika: Mapped[int] = mapped_column(
        ForeignKey("uzytkownik.id_uzytkownika", ondelete="CASCADE"), unique=True, nullable=False
    )
    specjalizacja: Mapped[str] = mapped_column(String(100), nullable=False)

    uzytkownik: Mapped["User"] = relationship(back_populates="trener")


class MembershipPlan(Base):
    __tablename__ = "karnet"

    id_karnetu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nazwa: Mapped[str] = mapped_column(String(100), nullable=False)
    typ_karnetu: Mapped[str] = mapped_column(String(20), nullable=False)  # SINGLE_CLUB, MULTI_CLUB
    cena: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    waznosc_w_dniach: Mapped[int] = mapped_column(Integer, nullable=False)
    aktywny: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ClientMembership(Base):
    __tablename__ = "karnet_klient"

    id_zakupu: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_klienta: Mapped[int] = mapped_column(ForeignKey("klient.id_klienta"), nullable=False, index=True)
    id_karnetu: Mapped[int] = mapped_column(ForeignKey("karnet.id_karnetu"), nullable=False)
    data_zakupu: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    data_waznosci: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="AKTYWNY")

    klient: Mapped["Client"] = relationship(back_populates="karnety")
    karnet: Mapped["MembershipPlan"] = relationship()
