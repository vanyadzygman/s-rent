from fastapi import APIRouter
from sqlalchemy import text

from src.db import engine

router = APIRouter()


@router.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("select 1"))
    return {"status": "ok"}
