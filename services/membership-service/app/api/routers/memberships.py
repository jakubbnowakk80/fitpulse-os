from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_roles
from app.schemas.membership import (
    ClientMembershipResponse,
    MembershipVerifyResponse,
    PlanCreateRequest,
    PlanResponse,
    PurchaseRequest,
)
from app.services.membership_service import MembershipService

router = APIRouter(prefix="/api/v1", tags=["Karnety i Członkostwa"])


@router.get("/plans", response_model=list[PlanResponse])
async def list_plans(db: AsyncSession = Depends(get_db)):
    return await MembershipService(db).list_plans()


@router.post("/plans", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
async def create_plan(
    dto: PlanCreateRequest,
    _user: dict = Depends(require_roles(["PRACOWNIK", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    return await MembershipService(db).create_plan(dto)


@router.post(
    "/memberships/purchase",
    response_model=ClientMembershipResponse,
    status_code=status.HTTP_201_CREATED,
)
async def purchase_membership(
    dto: PurchaseRequest,
    current_user: dict = Depends(require_roles(["KLIENT"])),
    db: AsyncSession = Depends(get_db),
):
    return await MembershipService(db).purchase_membership(current_user, dto.id_karnetu)


@router.get("/memberships/my", response_model=list[ClientMembershipResponse])
async def my_memberships(
    current_user: dict = Depends(require_roles(["KLIENT"])),
    db: AsyncSession = Depends(get_db),
):
    return await MembershipService(db).list_my_memberships(current_user)


@router.get("/memberships/verify/{client_id}", response_model=MembershipVerifyResponse)
async def verify_membership(client_id: int, db: AsyncSession = Depends(get_db)):
    return await MembershipService(db).verify_active(client_id)
