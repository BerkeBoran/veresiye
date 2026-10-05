from datetime import datetime, date

from pydantic import BaseModel, Field, model_validator
from decimal import Decimal


class SaleItemCreate(BaseModel):
    product_name: str
    quantity_kg: Decimal
    unit_price: Decimal
    vat_rate: Decimal = Decimal(0)


class SaleItemRead(BaseModel):
    id: int
    product_name: str
    quantity_kg: Decimal
    unit_price: Decimal
    vat_rate: Decimal
    line_subtotal: Decimal
    line_total: Decimal
    line_vat: Decimal


class SaleBase(BaseModel):
    note: str | None = None
    is_invoiced: bool = False
    items: list[SaleItemCreate] = Field(default_factory=list)
    document_no: str | None = None
    total: Decimal | None = Field(default=None, gt=0)
    vat_exempt: bool = False
    transport: bool = False
    transport_price: Decimal | None = None
    transport_vat_rate: Decimal = Decimal(20)
    due_date: date | None = None
    sale_date: date | None = None

    @model_validator(mode="after")
    def check_invoice_fields(self):
        if self.is_invoiced:
            if not (self.document_no and self.document_no.strip()):
                raise ValueError("Faturalı satışta belge numarası girmelisiniz.")
            if self.total is None:
                raise ValueError("Faturalı satışta toplam tutar girmelisiniz.")
        elif len(self.items) == 0:
            raise ValueError("Satışta en az bir ürün satırı olmalı.")
        return self



class SaleCreate(SaleBase):
    customer_id: int


class SaleRead(BaseModel):
    id: int
    customer_id: int
    note: str | None
    is_invoiced: bool
    subtotal: Decimal | None
    vat_amount: Decimal | None
    total: Decimal
    created_at: datetime
    items: list[SaleItemRead]
    document_no: str | None
    vat_exempt: bool
    transport: bool
    transport_price: Decimal | None
    transport_vat_rate: Decimal
    transport_tevkifat: Decimal
    transport_vat_amount: Decimal
    transport_total: Decimal
    due_date: date | None
    sale_date: date | None

    class Config:
        from_attributes = True


class SaleUpdate(SaleBase):
    pass
