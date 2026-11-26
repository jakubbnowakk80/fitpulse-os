from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import ClassSchedule, GroupClass, Gym


async def seed_initial_data(db: AsyncSession) -> None:
    gyms_exist = (await db.execute(select(Gym).limit(1))).scalar_one_or_none()
    if gyms_exist:
        return

    g1 = Gym(nazwa="FitPulse Kraków Centrum", adres="ul. Pawia 12", miasto="Kraków")
    g2 = Gym(nazwa="FitPulse Warszawa Mokotów", adres="ul. Domaniewska 44", miasto="Warszawa")
    g3 = Gym(nazwa="FitPulse Wrocław Rynek", adres="ul. Świdnicka 18", miasto="Wrocław")
    db.add_all([g1, g2, g3])
    await db.flush()

    c1 = GroupClass(nazwa="CrossTraining", opis="Intensywny trening funkcjonalny całego ciała.", domyslny_limit_miejsc=12)
    c2 = GroupClass(nazwa="Indoor Cycling", opis="Dynamiczny trening wydolnościowy na rowerach stacjonarnych.", domyslny_limit_miejsc=16)
    c3 = GroupClass(nazwa="Joga & Mobility", opis="Rozciąganie, mobilność stawów i praca z oddechem.", domyslny_limit_miejsc=10)
    c4 = GroupClass(nazwa="Pilates Core (Mała Grupa)", opis="Kameralne zajęcia wzmacniające mięśnie głębokie.", domyslny_limit_miejsc=2)
    db.add_all([c1, c2, c3, c4])
    await db.flush()

    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).replace(hour=17, minute=0, second=0, microsecond=0)
    day_after = tomorrow + timedelta(days=1)

    db.add_all(
        [
            ClassSchedule(
                id_zajec=c1.id_zajec,
                id_trenera=1,
                id_silowni=g1.id_silowni,
                data_rozpoczecia=tomorrow,
                data_zakonczenia=tomorrow + timedelta(hours=1),
                limit_miejsc=12,
                zajete_miejsca=0,
            ),
            ClassSchedule(
                id_zajec=c2.id_zajec,
                id_trenera=1,
                id_silowni=g2.id_silowni,
                data_rozpoczecia=tomorrow + timedelta(hours=1),
                data_zakonczenia=tomorrow + timedelta(hours=2),
                limit_miejsc=16,
                zajete_miejsca=0,
            ),
            ClassSchedule(
                id_zajec=c3.id_zajec,
                id_trenera=1,
                id_silowni=g3.id_silowni,
                data_rozpoczecia=day_after,
                data_zakonczenia=day_after + timedelta(hours=1),
                limit_miejsc=10,
                zajete_miejsca=0,
            ),
            ClassSchedule(
                id_zajec=c4.id_zajec,
                id_trenera=1,
                id_silowni=g1.id_silowni,
                data_rozpoczecia=day_after + timedelta(hours=1),
                data_zakonczenia=day_after + timedelta(hours=2),
                limit_miejsc=2,
                zajete_miejsca=0,
            ),
        ]
    )
    await db.commit()
