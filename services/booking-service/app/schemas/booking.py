from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GymCreateDTO(BaseModel):
    nazwa: str = Field(..., min_length=3, max_length=100)
    adres: str = Field(..., min_length=3, max_length=150)
    miasto: str = Field(..., min_length=2, max_length=80)


class GymResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_silowni: int
    nazwa: str
    adres: str
    miasto: str


class GroupClassResponseDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_zajec: int
    nazwa: str
    opis: str | None = None
    domyslny_limit_miejsc: int


class ScheduleCreateDTO(BaseModel):
    id_zajec: int
    id_trenera: int = 1
    id_silowni: int
    data_rozpoczecia: datetime
    data_zakonczenia: datetime
    limit_miejsc: int = Field(..., gt=0, le=200)


class ScheduleItemDTO(BaseModel):
    id_harmonogramu: int
    id_zajec: int
    nazwa_zajec: str
    opis_zajec: str | None = None
    id_silowni: int
    nazwa_silowni: str
    miasto: str
    id_trenera: int
    data_rozpoczecia: datetime
    data_zakonczenia: datetime
    limit_miejsc: int
    zajete_miejsca: int
    wolne_miejsca: int


class BookingCreateDTO(BaseModel):
    id_harmonogramu: int


class BookingResponseDTO(BaseModel):
    id_rezerwacji: int
    id_harmonogramu: int
    id_klienta: int
    nazwa_zajec: str
    nazwa_silowni: str
    data_rozpoczecia: datetime
    data_rezerwacji: datetime
    status: str


class ParticipantDTO(BaseModel):
    id_rezerwacji: int
    id_klienta: int
    status: str
    data_rezerwacji: datetime
