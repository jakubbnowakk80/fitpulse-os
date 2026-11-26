from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_roles
from app.schemas.booking import (
    GroupClassResponseDTO,
    GymCreateDTO,
    GymResponseDTO,
    ParticipantDTO,
    ScheduleCreateDTO,
    ScheduleItemDTO,
)
from app.services.booking_service import BookingService

router = APIRouter(prefix="/api/v1", tags=["Kluby i Grafik Zajęć"])


@router.get("/gyms", response_model=list[GymResponseDTO])
async def list_gyms(db: AsyncSession = Depends(get_db)):
    return await BookingService(db).list_gyms()


@router.post("/gyms", response_model=GymResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_gym(
    dto: GymCreateDTO,
    _user: dict = Depends(require_roles(["PRACOWNIK", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).create_gym(dto)


@router.get("/classes", response_model=list[GroupClassResponseDTO])
async def list_classes(db: AsyncSession = Depends(get_db)):
    return await BookingService(db).list_classes()


@router.get("/schedule", response_model=list[ScheduleItemDTO])
async def list_schedule(
    gym_id: int | None = Query(default=None, description="Filtruj po ID siłowni"),
    only_available: bool = Query(default=False, description="Pokaż tylko zajęcia z wolnymi miejscami"),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).list_schedule(gym_id=gym_id, only_available=only_available)


@router.post("/schedule", response_model=ScheduleItemDTO, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    dto: ScheduleCreateDTO,
    _user: dict = Depends(require_roles(["TRENER", "PRACOWNIK", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).create_schedule(dto)


@router.get("/schedule/{schedule_id}/participants", response_model=list[ParticipantDTO])
async def list_participants(
    schedule_id: int,
    _user: dict = Depends(require_roles(["TRENER", "PRACOWNIK", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).list_participants(schedule_id)
