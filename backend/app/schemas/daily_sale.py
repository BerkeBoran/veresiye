from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, model_validator, Field


class DailySaleBase(BaseModel):
    sale_date: date
    is_invoiced: bool = False
    customer_id: int | None = None
    document_no: str | None = None
    buyer_name: str | None = None
    place_of_shipment: str | None = None
    number_plate: str | None = None
    product_name: str | None = None
    kg: Decimal | None = None
    unit_price: Decimal | None = None
    vat_exempt: bool = False
    vat_rate: Decimal = Decimal("20")


class DailySaleCreate(DailySaleBase):
    total: Decimal | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check_invoice_fields(self):
        if self.is_invoiced:
            if self.customer_id is None:
                raise ValueError("Faturalı satışta müşteri seçilmeli.")
            if not (self.document_no and self.document_no.strip()):
                raise ValueError("Faturalı satışta belge numarası girmelisiniz.")
            if self.total is None:
                raise ValueError("Faturalı satışta toplam tutar girmelisiniz.")
        else:
            if self.kg is None or self.unit_price is None:
                raise ValueError("Faturasız satışta kg ve birim fiyatı girmelisiniz.")
            if self.customer_id is not None:
                raise ValueError("Faturasız satışta müşteri seçemezsiniz")
        return self


class DailySaleRead(DailySaleBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subtotal: Decimal | None
    vat_amount: Decimal | None
    total: Decimal
    created_at: datetime
