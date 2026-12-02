"""Minimal fleet API. No patient, location or operational ambulance data."""

import logging
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Ambulance
from app.schemas import AmbulanceCreate, AmbulancePage, AmbulanceRead, StatusUpdate

logger = logging.getLogger("ambulink")


@asynccontextmanager
async def lifespan(application: FastAPI):
    # Deliberately simple for a fresh local database; use migrations before production.
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


app = FastAPI(
    title="AmbuLink ING-06 - fictional fleet",
    version="1.0.0",
    description="Recruitment demonstration. Exclusively fictional data; local use only.",
    lifespan=lifespan,
)
Database = Annotated[Session, Depends(get_db)]


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # Do not return connection strings, SQL statements or exception messages.
    logger.error("Database operation failed: %s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.get("/health", tags=["Probes"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready", tags=["Probes"], responses={503: {"description": "Database unavailable"}})
def ready(db: Database) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ready"}


@app.get("/ambulances", response_model=AmbulancePage, tags=["Ambulances"])
def list_ambulances(
    db: Database,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict:
    total = db.scalar(select(func.count()).select_from(Ambulance))
    items = db.scalars(
        select(Ambulance).order_by(Ambulance.created_at, Ambulance.id).offset(offset).limit(limit)
    ).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def find_ambulance(db: Session, ambulance_id: UUID) -> Ambulance:
    ambulance = db.get(Ambulance, ambulance_id)
    if ambulance is None:
        raise HTTPException(status_code=404, detail="Ambulance not found")
    return ambulance


@app.get("/ambulances/{ambulance_id}", response_model=AmbulanceRead, tags=["Ambulances"])
def read_ambulance(ambulance_id: UUID, db: Database) -> Ambulance:
    return find_ambulance(db, ambulance_id)


@app.post(
    "/ambulances",
    response_model=AmbulanceRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Ambulances"],
    responses={409: {"description": "Vehicle code already exists"}},
)
def create_ambulance(payload: AmbulanceCreate, response: Response, db: Database) -> Ambulance:
    ambulance = Ambulance(**payload.model_dump())
    db.add(ambulance)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise HTTPException(status_code=409, detail="Vehicle code already exists") from None
        raise
    response.headers["Location"] = f"/ambulances/{ambulance.id}"
    return ambulance


@app.patch("/ambulances/{ambulance_id}/status", response_model=AmbulanceRead, tags=["Ambulances"])
def update_status(ambulance_id: UUID, payload: StatusUpdate, db: Database) -> Ambulance:
    ambulance = find_ambulance(db, ambulance_id)
    ambulance.status = payload.status
    db.commit()
    return ambulance
