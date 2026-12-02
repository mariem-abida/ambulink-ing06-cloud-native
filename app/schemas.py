"""Explicit input contracts and bounded pagination."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.models import AmbulanceStatus

VehicleCode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_upper=True,
        min_length=3,
        max_length=32,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9-]{2,31}$",
    ),
]
City = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class AmbulanceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_code: VehicleCode
    city: City
    status: AmbulanceStatus = AmbulanceStatus.AVAILABLE


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AmbulanceStatus


class AmbulanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    vehicle_code: str
    city: str
    status: AmbulanceStatus
    created_at: datetime
    updated_at: datetime


class AmbulancePage(BaseModel):
    items: list[AmbulanceRead]
    total: int
    limit: int
    offset: int
