from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.membership import Client, Employee, MembershipPlan, Trainer, User


async def seed_initial_data(db: AsyncSession) -> None:
    # 1. Plany karnetowe
    plans_exist = (await db.execute(select(MembershipPlan).limit(1))).scalar_one_or_none()
    if not plans_exist:
        db.add_all(
            [
                MembershipPlan(
                    nazwa="Single-Club Monthly",
                    typ_karnetu="SINGLE_CLUB",
                    cena=Decimal("149.00"),
                    waznosc_w_dniach=30,
                    aktywny=True,
                ),
                MembershipPlan(
                    nazwa="Multi-Club Open Monthly",
                    typ_karnetu="MULTI_CLUB",
                    cena=Decimal("219.00"),
                    waznosc_w_dniach=30,
                    aktywny=True,
                ),
                MembershipPlan(
                    nazwa="Multi-Club Quarterly VIP",
                    typ_karnetu="MULTI_CLUB",
                    cena=Decimal("599.00"),
                    waznosc_w_dniach=90,
                    aktywny=True,
                ),
            ]
        )

    # 2. Konta testowe dla wszystkich ról RBAC
    users_exist = (await db.execute(select(User).limit(1))).scalar_one_or_none()
    if not users_exist:
        admin = User(
            imie="Jakub",
            nazwisko="Nowak",
            email="admin@fitpulse.pl",
            haslo_hash=hash_password("admin123"),
            rola="ADMIN",
        )
        staff = User(
            imie="Anna",
            nazwisko="Kowalska",
            email="pracownik@fitpulse.pl",
            haslo_hash=hash_password("pracownik123"),
            rola="PRACOWNIK",
        )
        trainer_user = User(
            imie="Marek",
            nazwisko="Zieliński",
            email="trener@fitpulse.pl",
            haslo_hash=hash_password("trener123"),
            rola="TRENER",
        )
        client_user = User(
            imie="Karol",
            nazwisko="Witaszek",
            email="klient@fitpulse.pl",
            haslo_hash=hash_password("klient123"),
            rola="KLIENT",
        )
        db.add_all([admin, staff, trainer_user, client_user])
        await db.flush()

        db.add(Employee(id_uzytkownika=staff.id_uzytkownika, id_silowni=1, stanowisko="Recepcjonista"))
        db.add(Trainer(id_uzytkownika=trainer_user.id_uzytkownika, specjalizacja="CrossTraining & Trening Siłowy"))
        db.add(Client(id_uzytkownika=client_user.id_uzytkownika, data_rejestracji=date.today()))

    await db.commit()
