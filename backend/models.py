from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


class Camera(Base):
    """Модель камери"""

    __tablename__ = "cameras"  # назва таблиці в PostgreSQL

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(nullable=False)
    rtsp_url: Mapped[str] = mapped_column(nullable=False)
    location: Mapped[str | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
