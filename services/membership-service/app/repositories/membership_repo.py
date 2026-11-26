from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.membership import Client, ClientMembership, MembershipPlan, User


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def find_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.klient), selectinload(User.trener), selectinload(User.pracownik))
            .where(User.email == email)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def find_by_id(self, user_id: int) -> User | None:
        stmt = (
            select(User)
            .options(selectinload(User.klient), selectinload(User.trener), selectinload(User.pracownik))
            .where(User.id_uzytkownika == user_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_client_user(self, imie: str, nazwisko: str, email: str, haslo_hash: str) -> User:
        user = User(imie=imie, nazwisko=nazwisko, email=email, haslo_hash=haslo_hash, rola="KLIENT")
        self.db.add(user)
        await self.db.flush()

        client = Client(id_uzytkownika=user.id_uzytkownika, data_rejestracji=date.today())
        self.db.add(client)
        await self.db.commit()
        return await self.find_by_id(user.id_uzytkownika)


class MembershipRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_active_plans(self) -> list[MembershipPlan]:
        result = await self.db.execute(
            select(MembershipPlan).where(MembershipPlan.aktywny.is_(True)).order_by(MembershipPlan.cena)
        )
        return list(result.scalars().all())

    async def get_plan(self, plan_id: int) -> MembershipPlan | None:
        result = await self.db.execute(select(MembershipPlan).where(MembershipPlan.id_karnetu == plan_id))
        return result.scalar_one_or_none()

    async def create_plan(self, nazwa: str, typ_karnetu: str, cena, waznosc_w_dniach: int) -> MembershipPlan:
        plan = MembershipPlan(
            nazwa=nazwa,
            typ_karnetu=typ_karnetu,
            cena=cena,
            waznosc_w_dniach=waznosc_w_dniach,
            aktywny=True,
        )
        self.db.add(plan)
        await self.db.commit()
        await self.db.refresh(plan)
        return plan

    async def get_active_membership(self, client_id: int) -> ClientMembership | None:
        today = date.today()
        stmt = (
            select(ClientMembership)
            .options(selectinload(ClientMembership.karnet))
            .where(
                ClientMembership.id_klienta == client_id,
                ClientMembership.status == "AKTYWNY",
                ClientMembership.data_waznosci >= today,
            )
            .order_by(ClientMembership.data_waznosci.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().first()

    async def list_client_memberships(self, client_id: int) -> list[ClientMembership]:
        stmt = (
            select(ClientMembership)
            .options(selectinload(ClientMembership.karnet))
            .where(ClientMembership.id_klienta == client_id)
            .order_by(ClientMembership.data_zakupu.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def create_purchase(
        self, client_id: int, plan_id: int, data_zakupu: date, data_waznosci: date
    ) -> ClientMembership:
        record = ClientMembership(
            id_klienta=client_id,
            id_karnetu=plan_id,
            data_zakupu=data_zakupu,
            data_waznosci=data_waznosci,
            status="AKTYWNY",
        )
        self.db.add(record)
        await self.db.commit()
        stmt = (
            select(ClientMembership)
            .options(selectinload(ClientMembership.karnet))
            .where(ClientMembership.id_zakupu == record.id_zakupu)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one()
