from pydantic import BaseModel
from typing import Optional


# Схема для створення камери (те що приходить від фронтенду)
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

    # Це дозволяє Pydantic читати дані з SQLAlchemy моделі
    model_config = {"from_attributes": True}
