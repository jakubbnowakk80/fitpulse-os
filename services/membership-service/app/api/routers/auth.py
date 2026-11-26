from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.repositories.membership_repo import UserRepository
from app.schemas.membership import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.membership_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["Autoryzacja i Konta"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(dto: RegisterRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService(db).register(dto)


@router.post("/login", response_model=TokenResponse)
async def login(dto: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await AuthService(db).login(dto)


@router.get("/me", response_model=UserResponse)
async def me(current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await UserRepository(db).find_by_id(int(current_user["sub"]))
    return AuthService._to_user_response(user)
