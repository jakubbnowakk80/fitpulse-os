from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    imie: str = Field(..., min_length=2, max_length=80)
    nazwisko: str = Field(..., min_length=2, max_length=80)
    email: EmailStr
    haslo: str = Field(..., min_length=6, max_length=100)


class LoginRequest(BaseModel):
    email: EmailStr
    haslo: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_uzytkownika: int
    imie: str
    nazwisko: str
    email: str
    rola: str
    id_klienta: int | None = None
    id_trenera: int | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class PlanCreateRequest(BaseModel):
    nazwa: str = Field(..., min_length=3, max_length=100)
    typ_karnetu: Literal["SINGLE_CLUB", "MULTI_CLUB"]
    cena: Decimal = Field(..., gt=0)
    waznosc_w_dniach: int = Field(..., gt=0, le=3650)


class PlanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_karnetu: int
    nazwa: str
    typ_karnetu: str
    cena: Decimal
    waznosc_w_dniach: int
    aktywny: bool


class PurchaseRequest(BaseModel):
    id_karnetu: int


class ClientMembershipResponse(BaseModel):
    id_zakupu: int
    id_klienta: int
    id_karnetu: int
    nazwa_karnetu: str
    typ_karnetu: str
    data_zakupu: date
    data_waznosci: date
    status: str


class MembershipVerifyResponse(BaseModel):
    id_klienta: int
    active: bool
    nazwa_karnetu: str | None = None
    data_waznosci: date | None = None
