"""Database constraints remain authoritative during concurrent writes."""

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class AmbulanceStatus(enum.StrEnum):
    AVAILABLE = "AVAILABLE"
    ON_MISSION = "ON_MISSION"
    MAINTENANCE = "MAINTENANCE"


class Ambulance(Base):
    __tablename__ = "ambulances"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    vehicle_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    city: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[AmbulanceStatus] = mapped_column(
        Enum(AmbulanceStatus, name="ambulance_status"),
        default=AmbulanceStatus.AVAILABLE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
