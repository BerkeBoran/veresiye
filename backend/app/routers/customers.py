from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from fastapi.responses import Response

from app.database import get_db
from app.models.customer import Customer
from app.models.legacy_movement import LegacyMovement
from app.models.payment import Payment
from app.models.sale import Sale
from app.models.daily_sale import DailySale
from app.models.shipment import Shipment
from app.schemas.customer import CustomerCreate, CustomerRead, CustomerUpdate, CustomerWithBalance
from app.schemas.statement import CustomerStatement
from app.schemas.legacy_movement import LegacyMovementRead
from app.services.customer_service import calculate_balance
from app.services.export_service import build_statement_excel


router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("/", response_model=CustomerRead)
def create_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    new_customer = Customer(**customer.model_dump())
    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)
    return new_customer


@router.get("/", response_model=list[CustomerRead])
def list_customers(db: Session = Depends(get_db)):
    return db.query(Customer).all()


@router.get("/balances", response_model=list[CustomerWithBalance])
def customer_with_balances(db: Session = Depends(get_db)):
    sales_by_customer = dict(
        db.query(Sale.customer_id, func.sum(Sale.total))
        .join(Customer, Customer.id == Sale.customer_id)
        .filter((Customer.opening_balance_date.is_(None)) | (Sale.sale_date >= Customer.opening_balance_date))
        .group_by(Sale.customer_id)
        .all()
    )

    payments_by_customer = dict(
        db.query(Payment.customer_id, func.sum(Payment.amount))
        .join(Customer, Customer.id == Payment.customer_id)
        .filter(Payment.direction == "in")
        .filter((Customer.opening_balance_date.is_(None)) | (Payment.payment_date >= Customer.opening_balance_date))
        .group_by(Payment.customer_id)
        .all()
    )

    shipments_by_customer = dict(
        db.query(Shipment.customer_id, func.sum(Shipment.total))
        .join(Customer, Customer.id == Shipment.customer_id)
        .filter((Customer.opening_balance_date.is_(None)) | (Shipment.shipment_date >= Customer.opening_balance_date))
        .group_by(Shipment.customer_id)
        .all()
    )

    daily_sales_by_customer = dict(
        db.query(DailySale.customer_id, func.sum(DailySale.total))
        .join(Customer, Customer.id == DailySale.customer_id)
        .filter(DailySale.customer_id.isnot(None))
        .filter((Customer.opening_balance_date.is_(None)) | (DailySale.sale_date >= Customer.opening_balance_date))
        .group_by(DailySale.customer_id)
        .all()
    )

    result = []
    for customer in db.query(Customer).all():
        total_sales = sales_by_customer.get(customer.id, Decimal(0))
        total_payments = payments_by_customer.get(customer.id, Decimal(0))
        total_shipments = shipments_by_customer.get(customer.id, Decimal(0))
        total_daily_sales = daily_sales_by_customer.get(customer.id, Decimal(0))
        result.append(
            CustomerWithBalance(
                **CustomerRead.model_validate(customer).model_dump(),
                total_sales=total_sales,
                total_payments=total_payments,
                total_shipments=total_shipments,
                total_daily_sales=total_daily_sales,
                balance=(customer.opening_balance or Decimal(0)) + total_sales + total_shipments + total_daily_sales - total_payments,
            )
        )
    return result


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(customer_id: int, customer_update: CustomerUpdate, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return HTTPException(status_code=404, detail="Customer not found")

    for field, value in customer_update.model_dump(exclude_unset=True).items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/{customer_id}")
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return HTTPException(status_code=404, detail="Customer not found")
    db.delete(customer)
    db.commit()
    return customer


@router.get("/{customer_id}/balance")
def get_customer_balance(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return HTTPException(status_code=404, detail="Customer not found")

    result = calculate_balance(customer)
    return {
        "customer_id": customer_id,
        **result
    }


@router.get("/{customer_id}/statement", response_model=CustomerStatement)
def get_customer_statement(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return HTTPException(status_code=404, detail="Customer not found")

    totals = calculate_balance(customer)
    return {
        "customer": customer,
        "total_sales": totals["total_sales"],
        "total_payments": totals["total_payments"],
        "total_shipments": totals["total_shipments"],
        "balance": totals["balance"],
        "sales": customer.sales,
        "shipments": customer.shipments,
        "total_daily_sales": totals["total_daily_sales"],
        "daily_sales": customer.daily_sales,
        "payments": [payments for payments in customer.payments if payments.direction == "in" ]
    }


@router.get("/{customer_id}/statement/excel")
def statement_excel(customer_id: int, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        return HTTPException(status_code=404, detail="Customer not found")

    totals = calculate_balance(customer)
    content = build_statement_excel(customer, customer.sales, customer.payments, totals)

    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="ekstre_{customer_id}.xlsx"'},
    )


@router.get("/{customer_id}/legacy", response_model=list[LegacyMovementRead])
def get_customer_legacy(customer_id: int, db: Session = Depends(get_db)):
    if db.get(Customer, customer_id) is None:
        raise HTTPException(status_code=404, detail="Müşteri bulunamadı")
    return (
        db.query(LegacyMovement)
        .filter(LegacyMovement.customer_id == customer_id)
        .order_by(LegacyMovement.movement_date, LegacyMovement.id)
        .all()
    )


