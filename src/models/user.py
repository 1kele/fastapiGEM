from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base
from src.enums.user_role import UserRole


class UserORM(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "hash_password IS NOT NULL OR google_id IS NOT NULL OR email_verified_at IS NOT NULL",
            name="ck_users_auth_method",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str | None]
    last_name: Mapped[str | None]
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hash_password: Mapped[str | None]
    phone: Mapped[str | None] = mapped_column(unique=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    city_id: Mapped[int | None] = mapped_column(
        ForeignKey("cities.id", ondelete="RESTRICT")
    )
    organization: Mapped[str | None] = mapped_column(String(255))
    experience: Mapped[int | None]
    address: Mapped[str | None] = mapped_column(String(150))
    passport_photo_storage_key: Mapped[str | None]
    profile_photo_storage_key: Mapped[str | None]
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(
            UserRole,
            name="user_roles",
            values_callable=lambda cls: [e.value for e in cls],
        ),
        nullable=False,
        default=UserRole.USER,
    )
    google_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    is_profile_completed: Mapped[bool] = mapped_column(default=False, nullable=False)
