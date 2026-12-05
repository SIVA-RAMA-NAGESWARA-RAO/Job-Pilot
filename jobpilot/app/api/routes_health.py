from fastapi import APIRouter, Depends
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import Job
from app.schemas import HealthOut

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut)
def health(session: Session = Depends(get_session)) -> HealthOut:
    try:
        session.execute(text("SELECT 1"))
        n = session.scalar(select(func.count()).select_from(Job))
        return HealthOut(status="ok", db=True, jobs=n)
    except Exception:
        return HealthOut(status="degraded", db=False)
