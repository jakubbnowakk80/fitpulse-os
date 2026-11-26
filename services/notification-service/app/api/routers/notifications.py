from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.notification import Notification
from app.schemas.notification import NotificationResponseDTO

router = APIRouter(prefix="/api/v1/notifications", tags=["Powiadomienia (EDA)"])


@router.get("/my", response_model=list[NotificationResponseDTO])
async def my_notifications(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user_id = int(current_user["sub"])
    stmt = (
        select(Notification)
        .where(Notification.id_uzytkownika == user_id)
        .order_by(Notification.data_utworzenia.desc())
        .limit(50)
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


@router.get("", response_model=list[NotificationResponseDTO])
async def all_notifications(
    _user: dict = Depends(require_roles(["PRACOWNIK", "ADMIN"])),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Notification).order_by(Notification.data_utworzenia.desc()).limit(100)
    res = await db.execute(stmt)
    return list(res.scalars().all())
