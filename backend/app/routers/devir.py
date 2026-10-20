from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.devir_service import yil_devri

router = APIRouter(prefix="/devir", tags=["devir"])


@router.post("/")
def yil_sonu_devri(yil: int, db: Session = Depends(get_db)):
    if yil < 2000 or yil > 2100:
        raise HTTPException(status_code=400, detail="Geçersiz yıl.")
    return yil_devri(db, date(yil, 1, 1))
