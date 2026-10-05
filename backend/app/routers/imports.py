from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.legacy_movement import LegacyMovement
from app.services.terkon_service import parse_backup, summarize, save_accounts

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post("/terkon")
async def import_terkon(request:Request, dry_run: bool = True, db: Session = Depends(get_db)):
    data = await request.body()
    try:
        backup_day, accounts = parse_backup(data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    summary = summarize(backup_day, accounts)
    if dry_run:
        return summary

    if db.query(LegacyMovement).first() is not None:
        raise HTTPException(status_code=409, detail="Terkon verileri daha önce aktarılmış.")

    save_accounts(db, backup_day, accounts)
    db.commit()
    return summary