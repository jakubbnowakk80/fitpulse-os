from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.booking import ClassBooking, ClassSchedule, GroupClass, Gym


class ScheduleRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_gyms(self) -> list[Gym]:
        res = await self.db.execute(select(Gym).order_by(Gym.miasto, Gym.nazwa))
        return list(res.scalars().all())

    async def create_gym(self, nazwa: str, adres: str, miasto: str) -> Gym:
        gym = Gym(nazwa=nazwa, adres=adres, miasto=miasto)
        self.db.add(gym)
        await self.db.commit()
        await self.db.refresh(gym)
        return gym

    async def list_classes(self) -> list[GroupClass]:
        res = await self.db.execute(select(GroupClass).order_by(GroupClass.nazwa))
        return list(res.scalars().all())

    async def list_filtered(
        self,
        gym_id: int | None = None,
        only_available: bool = False,
        date_from: datetime | None = None,
    ) -> list[ClassSchedule]:
        stmt = (
            select(ClassSchedule)
            .options(selectinload(ClassSchedule.zajecia), selectinload(ClassSchedule.silownia))
            .order_by(ClassSchedule.data_rozpoczecia)
        )
        if gym_id is not None:
            stmt = stmt.where(ClassSchedule.id_silowni == gym_id)
        if only_available:
            stmt = stmt.where(ClassSchedule.zajete_miejsca < ClassSchedule.limit_miejsc)
        if date_from is not None:
            stmt = stmt.where(ClassSchedule.data_rozpoczecia >= date_from)

        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_for_update(self, schedule_id: int) -> ClassSchedule | None:
        # Pobiera rekord harmonogramu z pesymistyczną blokadą wiersza (SELECT ... FOR UPDATE)
        stmt = (
            select(ClassSchedule)
            .options(selectinload(ClassSchedule.zajecia), selectinload(ClassSchedule.silownia))
            .where(ClassSchedule.id_harmonogramu == schedule_id)
            .with_for_update()
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def create_schedule(
        self,
        id_zajec: int,
        id_trenera: int,
        id_silowni: int,
        data_rozpoczecia: datetime,
        data_zakonczenia: datetime,
        limit_miejsc: int,
    ) -> ClassSchedule:
        sched = ClassSchedule(
            id_zajec=id_zajec,
            id_trenera=id_trenera,
            id_silowni=id_silowni,
            data_rozpoczecia=data_rozpoczecia,
            data_zakonczenia=data_zakonczenia,
            limit_miejsc=limit_miejsc,
            zajete_miejsca=0,
        )
        self.db.add(sched)
        await self.db.commit()
        stmt = (
            select(ClassSchedule)
            .options(selectinload(ClassSchedule.zajecia), selectinload(ClassSchedule.silownia))
            .where(ClassSchedule.id_harmonogramu == sched.id_harmonogramu)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one()


class BookingRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def find_existing(self, schedule_id: int, client_id: int) -> ClassBooking | None:
        stmt = select(ClassBooking).where(
            ClassBooking.id_harmonogramu == schedule_id,
            ClassBooking.id_klienta == client_id,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_by_id(self, booking_id: int) -> ClassBooking | None:
        stmt = (
            select(ClassBooking)
            .options(
                selectinload(ClassBooking.harmonogram).selectinload(ClassSchedule.zajecia),
                selectinload(ClassBooking.harmonogram).selectinload(ClassSchedule.silownia),
            )
            .where(ClassBooking.id_rezerwacji == booking_id)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def find_by_client(self, client_id: int) -> list[ClassBooking]:
        stmt = (
            select(ClassBooking)
            .options(
                selectinload(ClassBooking.harmonogram).selectinload(ClassSchedule.zajecia),
                selectinload(ClassBooking.harmonogram).selectinload(ClassSchedule.silownia),
            )
            .where(ClassBooking.id_klienta == client_id)
            .order_by(ClassBooking.data_rezerwacji.desc())
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_participants(self, schedule_id: int) -> list[ClassBooking]:
        stmt = (
            select(ClassBooking)
            .where(
                ClassBooking.id_harmonogramu == schedule_id,
                ClassBooking.status == "POTWIERDZONA",
            )
            .order_by(ClassBooking.data_rezerwacji)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())
