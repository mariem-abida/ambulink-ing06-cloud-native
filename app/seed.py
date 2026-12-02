"""Idempotent, non-destructive seed; safe to run twice or concurrently."""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Ambulance, AmbulanceStatus

DEMO_ROWS = (
    {"vehicle_code": "DEMO-001", "city": "Ville-Fictive-A", "status": AmbulanceStatus.AVAILABLE},
    {"vehicle_code": "DEMO-002", "city": "Ville-Fictive-B", "status": AmbulanceStatus.ON_MISSION},
    {"vehicle_code": "DEMO-003", "city": "Ville-Fictive-C", "status": AmbulanceStatus.MAINTENANCE},
)


def seed_demo(session: Session) -> int:
    statement = (
        insert(Ambulance)
        .values(list(DEMO_ROWS))
        .on_conflict_do_nothing(index_elements=[Ambulance.vehicle_code])
        .returning(Ambulance.id)
    )
    inserted = len(session.execute(statement).all())
    session.commit()
    return inserted


if __name__ == "__main__":
    with SessionLocal() as session:
        print(f"Fictional demo rows inserted: {seed_demo(session)}")
