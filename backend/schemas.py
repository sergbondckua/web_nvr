from pydantic import BaseModel
from typing import Optional
from backend.enums import UserRole


# --- Камери ---
# Схема для створення камери
class CameraCreate(BaseModel):
    name: str
    rtsp_url: str
    location: Optional[str] = None  # необов'язкове поле


# Схема для оновлення камери (всі поля необов'язкові)
class CameraUpdate(BaseModel):
    name: Optional[str] = None
    rtsp_url: Optional[str] = None
    location: Optional[str] = None
    is_active: Optional[bool] = None


# Схема для відповіді (те що повертаємо фронтенду)
# Включає id та is_active які генеруються на бекенді
class CameraResponse(BaseModel):
    id: int
    name: str
    rtsp_url: str
    location: Optional[str] = None
    is_active: bool
    hls_url: str = ""  # URL для браузера

    # Це дозволяє Pydantic читати дані з SQLAlchemy моделі
    model_config = {"from_attributes": True}


# --- Користувачі ---


# Створення користувача
class UserCreate(BaseModel):
    username: str
    password: str
    role: Optional[UserRole] = UserRole.viewer


class UserResponse(BaseModel):
    id: int
    username: str
    role: UserRole
    is_active: bool

    model_config = {"from_attributes": True}


# --- Токени ---


class Token(BaseModel):
    access_token: str
    token_type: str  # завжди "bearer"


class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[UserRole] = None
