from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.integration.membership_client import membership_client
from app.integration.publisher import event_publisher
from app.models.booking import ClassBooking, ClassSchedule
from app.repositories.booking_repo import BookingRepository, ScheduleRepository
from app.schemas.booking import (
    BookingResponseDTO,
    GymCreateDTO,
    ParticipantDTO,
    ScheduleCreateDTO,
    ScheduleItemDTO,
)


class BookingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.schedules = ScheduleRepository(db)
        self.bookings = BookingRepository(db)

    @staticmethod
    def _to_schedule_dto(sched: ClassSchedule) -> ScheduleItemDTO:
        return ScheduleItemDTO(
            id_harmonogramu=sched.id_harmonogramu,
            id_zajec=sched.id_zajec,
            nazwa_zajec=sched.zajecia.nazwa,
            opis_zajec=sched.zajecia.opis,
            id_silowni=sched.id_silowni,
            nazwa_silowni=sched.silownia.nazwa,
            miasto=sched.silownia.miasto,
            id_trenera=sched.id_trenera,
            data_rozpoczecia=sched.data_rozpoczecia,
            data_zakonczenia=sched.data_zakonczenia,
            limit_miejsc=sched.limit_miejsc,
            zajete_miejsca=sched.zajete_miejsca,
            wolne_miejsca=max(0, sched.limit_miejsc - sched.zajete_miejsca),
        )

    @staticmethod
    def _to_booking_dto(booking: ClassBooking) -> BookingResponseDTO:
        return BookingResponseDTO(
            id_rezerwacji=booking.id_rezerwacji,
            id_harmonogramu=booking.id_harmonogramu,
            id_klienta=booking.id_klienta,
            nazwa_zajec=booking.harmonogram.zajecia.nazwa,
            nazwa_silowni=booking.harmonogram.silownia.nazwa,
            data_rozpoczecia=booking.harmonogram.data_rozpoczecia,
            data_rezerwacji=booking.data_rezerwacji,
            status=booking.status,
        )

    async def list_gyms(self):
        return await self.schedules.list_gyms()

    async def create_gym(self, dto: GymCreateDTO):
        return await self.schedules.create_gym(dto.nazwa, dto.adres, dto.miasto)

    async def list_classes(self):
        return await self.schedules.list_classes()

    async def list_schedule(
        self, gym_id: int | None = None, only_available: bool = False
    ) -> list[ScheduleItemDTO]:
        rows = await self.schedules.list_filtered(gym_id=gym_id, only_available=only_available)
        return [self._to_schedule_dto(r) for r in rows]

    async def create_schedule(self, dto: ScheduleCreateDTO) -> ScheduleItemDTO:
        if dto.data_zakonczenia <= dto.data_rozpoczecia:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Data zakończenia musi być późniejsza niż data rozpoczęcia.",
            )
        sched = await self.schedules.create_schedule(
            id_zajec=dto.id_zajec,
            id_trenera=dto.id_trenera,
            id_silowni=dto.id_silowni,
            data_rozpoczecia=dto.data_rozpoczecia,
            data_zakonczenia=dto.data_zakonczenia,
            limit_miejsc=dto.limit_miejsc,
        )
        return self._to_schedule_dto(sched)

    async def reserve_seat(self, user_claims: dict, schedule_id: int) -> BookingResponseDTO:
        client_id = user_claims.get("id_klienta")
        if not client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tylko użytkownik z rolą KLIENT może rezerwować zajęcia.",
            )

        # 1. Synchroniczna weryfikacja aktywnego karnetu w membership-service
        has_active = await membership_client.verify_active_membership(client_id)
        if not has_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Brak aktywnego karnetu. Wykup karnet, aby zapisać się na zajęcia.",
            )

        # 2. Transakcja z blokadą pesymistyczną SELECT ... FOR UPDATE (eliminacja overbookingu)
        sched = await self.schedules.get_for_update(schedule_id)
        if not sched:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wybrane zajęcia nie istnieją.")

        existing = await self.bookings.find_existing(schedule_id, client_id)
        if existing and existing.status == "POTWIERDZONA":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Jesteś już zapisany na te zajęcia.",
            )

        if sched.zajete_miejsca >= sched.limit_miejsc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Brak wolnych miejsc na wybrane zajęcia.",
            )

        if existing and existing.status == "ANULOWANA":
            existing.status = "POTWIERDZONA"
            existing.data_rezerwacji = datetime.now(timezone.utc)
            booking = existing
        else:
            booking = ClassBooking(
                id_harmonogramu=schedule_id,
                id_klienta=client_id,
                status="POTWIERDZONA",
            )
            self.db.add(booking)

        sched.zajete_miejsca += 1
        await self.db.commit()

        loaded = await self.bookings.get_by_id(booking.id_rezerwacji)

        # 3. Asynchroniczna publikacja zdarzenia do RabbitMQ
        await event_publisher.publish(
            routing_key="booking.created",
            payload={
                "event_type": "booking.created",
                "id_uzytkownika": int(user_claims["sub"]),
                "id_klienta": client_id,
                "email": user_claims.get("email"),
                "id_rezerwacji": loaded.id_rezerwacji,
                "nazwa_zajec": loaded.harmonogram.zajecia.nazwa,
                "nazwa_silowni": loaded.harmonogram.silownia.nazwa,
                "data_rozpoczecia": str(loaded.harmonogram.data_rozpoczecia),
            },
        )
        return self._to_booking_dto(loaded)

    async def cancel_reservation(self, user_claims: dict, booking_id: int) -> BookingResponseDTO:
        client_id = user_claims.get("id_klienta")
        booking = await self.bookings.get_by_id(booking_id)
        if not booking or booking.id_klienta != client_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nie znaleziono rezerwacji.")
        if booking.status == "ANULOWANA":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Rezerwacja została już anulowana.")

        sched = await self.schedules.get_for_update(booking.id_harmonogramu)
        booking.status = "ANULOWANA"
        if sched and sched.zajete_miejsca > 0:
            sched.zajete_miejsca -= 1
        await self.db.commit()

        loaded = await self.bookings.get_by_id(booking_id)
        await event_publisher.publish(
            routing_key="booking.cancelled",
            payload={
                "event_type": "booking.cancelled",
                "id_uzytkownika": int(user_claims["sub"]),
                "id_klienta": client_id,
                "email": user_claims.get("email"),
                "id_rezerwacji": loaded.id_rezerwacji,
                "nazwa_zajec": loaded.harmonogram.zajecia.nazwa,
                "nazwa_silowni": loaded.harmonogram.silownia.nazwa,
            },
        )
        return self._to_booking_dto(loaded)

    async def list_my_bookings(self, user_claims: dict) -> list[BookingResponseDTO]:
        client_id = user_claims.get("id_klienta")
        if not client_id:
            return []
        rows = await self.bookings.find_by_client(client_id)
        return [self._to_booking_dto(r) for r in rows]

    async def list_participants(self, schedule_id: int) -> list[ParticipantDTO]:
        rows = await self.bookings.list_participants(schedule_id)
        return [
            ParticipantDTO(
                id_rezerwacji=r.id_rezerwacji,
                id_klienta=r.id_klienta,
                status=r.status,
                data_rezerwacji=r.data_rezerwacji,
            )
            for r in rows
        ]
