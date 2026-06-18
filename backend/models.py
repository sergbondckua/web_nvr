from sqlalchemy import Enum as SQLEnum

from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base
from backend.enums import UserRole


class Camera(Base):
    """Модель камери"""

    __tablename__ = "cameras"  # назва таблиці в PostgreSQL

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    rtsp_url: Mapped[str] = mapped_column(nullable=False)
    location: Mapped[str | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)


class User(Base):
    """Модель користувача"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole, name="user_role"),
        default=UserRole.viewer,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(default=True)
