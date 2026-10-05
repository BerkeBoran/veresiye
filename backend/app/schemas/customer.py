from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class CustomerBase(BaseModel):
    name: str
    surname: str | None = None
    company_name: str | None = None
    email: str | None = None
    phone_number: str | None = None
    tax_number: str | None = None
    notes: str | None = None
    address: str | None = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: str | None = None
    surname: str | None = None
    company_name: str | None = None
    email: str | None = None
    phone_number: str | None = None
    tax_number: str | None = None
    notes: str | None = None
    address: str | None = None


class CustomerRead(CustomerBase):
    id: int
    opening_balance: Decimal = Decimal(0)
    opening_balance_date: date | None = None

    class Config:
        from_attributes = True


class CustomerWithBalance(CustomerRead):
    total_sales: Decimal
    total_payments: Decimal
    total_shipments: Decimal
    total_daily_sales: Decimal
    balance: Decimal