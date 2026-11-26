from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_roles
from app.schemas.booking import BookingCreateDTO, BookingResponseDTO
from app.services.booking_service import BookingService

router = APIRouter(prefix="/api/v1/bookings", tags=["Rezerwacje Zajęć"])


@router.post("", response_model=BookingResponseDTO, status_code=status.HTTP_201_CREATED)
async def create_booking(
    dto: BookingCreateDTO,
    current_user: dict = Depends(require_roles(["KLIENT"])),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).reserve_seat(current_user, dto.id_harmonogramu)


@router.delete("/{booking_id}", response_model=BookingResponseDTO)
async def cancel_booking(
    booking_id: int,
    current_user: dict = Depends(require_roles(["KLIENT"])),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).cancel_reservation(current_user, booking_id)


@router.get("/my", response_model=list[BookingResponseDTO])
async def my_bookings(
    current_user: dict = Depends(require_roles(["KLIENT"])),
    db: AsyncSession = Depends(get_db),
):
    return await BookingService(db).list_my_bookings(current_user)
