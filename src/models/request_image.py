from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base

if TYPE_CHECKING:
    from src.models.request import RequestsORM


class RequestImageORM(Base):
    __tablename__ = "request_images"

    __table_args__ = (
        CheckConstraint("position >= 0", name="ch_request_position_positive"),
        UniqueConstraint("request_id", "position", name="uq_request_images_position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(
        ForeignKey("requests.id", ondelete="CASCADE"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(nullable=False)
    position: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[date] = mapped_column(
        Date, nullable=False, default=func.current_date()
    )
    request: Mapped[RequestsORM] = relationship(back_populates="images", lazy="raise")
