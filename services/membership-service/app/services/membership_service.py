from datetime import date, timedelta

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.messaging.publisher import event_publisher
from app.repositories.membership_repo import MembershipRepository, UserRepository
from app.schemas.membership import (
    ClientMembershipResponse,
    LoginRequest,
    MembershipVerifyResponse,
    PlanCreateRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.users = UserRepository(db)

    @staticmethod
    def _to_user_response(user) -> UserResponse:
        return UserResponse(
            id_uzytkownika=user.id_uzytkownika,
            imie=user.imie,
            nazwisko=user.nazwisko,
            email=user.email,
            rola=user.rola,
            id_klienta=user.klient.id_klienta if user.klient else None,
            id_trenera=user.trener.id_trenera if user.trener else None,
        )

    async def register(self, dto: RegisterRequest) -> UserResponse:
        existing = await self.users.find_by_email(dto.email)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Użytkownik o podanym adresie e-mail już istnieje.",
            )
        user = await self.users.create_client_user(
            imie=dto.imie,
            nazwisko=dto.nazwisko,
            email=dto.email,
            haslo_hash=hash_password(dto.haslo),
        )
        return self._to_user_response(user)

    async def login(self, dto: LoginRequest) -> TokenResponse:
        user = await self.users.find_by_email(dto.email)
        if not user or not verify_password(dto.haslo, user.haslo_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Nieprawidłowy adres e-mail lub hasło.",
            )

        user_resp = self._to_user_response(user)
        token = create_access_token(
            {
                "sub": str(user.id_uzytkownika),
                "email": user.email,
                "rola": user.rola,
                "id_klienta": user_resp.id_klienta,
                "id_trenera": user_resp.id_trenera,
            }
        )
        return TokenResponse(access_token=token, user=user_resp)


class MembershipService:
    def __init__(self, db: AsyncSession) -> None:
        self.repo = MembershipRepository(db)

    @staticmethod
    def _to_response(record) -> ClientMembershipResponse:
        return ClientMembershipResponse(
            id_zakupu=record.id_zakupu,
            id_klienta=record.id_klienta,
            id_karnetu=record.id_karnetu,
            nazwa_karnetu=record.karnet.nazwa,
            typ_karnetu=record.karnet.typ_karnetu,
            data_zakupu=record.data_zakupu,
            data_waznosci=record.data_waznosci,
            status=record.status,
        )

    async def list_plans(self):
        return await self.repo.list_active_plans()

    async def create_plan(self, dto: PlanCreateRequest):
        return await self.repo.create_plan(
            nazwa=dto.nazwa,
            typ_karnetu=dto.typ_karnetu,
            cena=dto.cena,
            waznosc_w_dniach=dto.waznosc_w_dniach,
        )

    async def purchase_membership(self, user_claims: dict, plan_id: int) -> ClientMembershipResponse:
        client_id = user_claims.get("id_klienta")
        if not client_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tylko konto z profilem KLIENT może wykupić karnet.",
            )

        plan = await self.repo.get_plan(plan_id)
        if not plan or not plan.aktywny:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wybrany karnet nie istnieje.")

        active = await self.repo.get_active_membership(client_id)
        if active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Posiadasz już aktywny karnet '{active.karnet.nazwa}' ważny do {active.data_waznosci}.",
            )

        today = date.today()
        valid_until = today + timedelta(days=plan.waznosc_w_dniach)
        purchase = await self.repo.create_purchase(client_id, plan.id_karnetu, today, valid_until)

        await event_publisher.publish(
            routing_key="membership.purchased",
            payload={
                "event_type": "membership.purchased",
                "id_uzytkownika": int(user_claims["sub"]),
                "id_klienta": client_id,
                "email": user_claims.get("email"),
                "nazwa_karnetu": plan.nazwa,
                "cena": str(plan.cena),
                "data_waznosci": str(valid_until),
            },
        )
        return self._to_response(purchase)

    async def list_my_memberships(self, user_claims: dict) -> list[ClientMembershipResponse]:
        client_id = user_claims.get("id_klienta")
        if not client_id:
            return []
        rows = await self.repo.list_client_memberships(client_id)
        return [self._to_response(r) for r in rows]

    async def verify_active(self, client_id: int) -> MembershipVerifyResponse:
        active = await self.repo.get_active_membership(client_id)
        if not active:
            return MembershipVerifyResponse(id_klienta=client_id, active=False)
        return MembershipVerifyResponse(
            id_klienta=client_id,
            active=True,
            nazwa_karnetu=active.karnet.nazwa,
            data_waznosci=active.data_waznosci,
        )
