from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.filters import filter_by_date_range
from app.database import get_db
from app.models.customer import Customer
from app.models.daily_sale import DailySale
from app.schemas.daily_sale import DailySaleRead, DailySaleCreate
from app.services.daily_sale_service import daily_sale_totals

router = APIRouter(prefix="/daily-sales", tags=["daily-sales"])


def check_customer(db: Session, customer_id: int | None) -> None:
    if customer_id is not None and db.get(Customer, customer_id) is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı.")


@router.post("/", response_model=DailySaleRead)
def create_daily_sale(payload: DailySaleCreate, db: Session = Depends(get_db)):
    check_customer(db, payload.customer_id)

    daily_sale = DailySale(**payload.model_dump(exclude={"total"}), **daily_sale_totals(payload))

    db.add(daily_sale)
    db.commit()
    db.refresh(daily_sale)
    return daily_sale


@router.get("/", response_model=list[DailySaleRead])
def list_daily_sales(date_from: date | None = None, date_to: date | None = None,db: Session = Depends(get_db)):
    query = filter_by_date_range(db.query(DailySale), DailySale.sale_date, date_from, date_to)
    return (query.order_by(DailySale.sale_date.desc(), DailySale.id.desc()).all())


@router.put("/{daily_sale_id}", response_model=DailySaleRead)
def update_daily_sale(daily_sale_id: int, payload: DailySaleCreate, db: Session = Depends(get_db)):
    daily_sale = db.get(DailySale, daily_sale_id)
    if daily_sale is None:
        raise HTTPException(status_code=404, detail="Günlük satış bulunamadı.")
    check_customer(db, payload.customer_id)

    values = {**payload.model_dump(exclude={"total"}), **daily_sale_totals(payload)}
    for field, value in values.items():
        setattr(daily_sale, field, value)
    if not daily_sale.is_invoiced:
        daily_sale.document_no = None

    db.commit()
    db.refresh(daily_sale)
    return daily_sale


@router.delete("/{daily_sale_id}")
def delete_daily_sale(daily_sale_id: int, db: Session = Depends(get_db)):
    daily_sale = db.query(DailySale).filter(DailySale.id == daily_sale_id).first()
    if daily_sale is None:
        raise HTTPException(status_code=404, detail="DailySale not found")
    db.delete(daily_sale)
    db.commit()
    return {"Bilgi": "Günlük Satış Silindi"}
