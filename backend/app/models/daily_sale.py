from sqlalchemy import Column, Integer, Date, String, Numeric, Boolean, func, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


class DailySale(Base):
    __tablename__ = "daily_sales"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", name="fk_daily_sales_customer_id"), nullable=True)

    is_invoiced = Column(Boolean, nullable=False, server_default="0")
    document_no = Column(String, nullable=True)
    buyer_name = Column(String, nullable=True)
    sale_date = Column(Date, nullable=False)
    place_of_shipment = Column(String, nullable=True)
    number_plate = Column(String, nullable=True)
    product_name = Column(String, nullable=True)

    kg = Column(Numeric(10,3), nullable=True)
    unit_price = Column(Numeric(12,2), nullable=True)
    vat_exempt = Column(Boolean, nullable=False, server_default="0")
    vat_rate = Column(Numeric(5,2), nullable=False, server_default="20")

    subtotal = Column(Numeric(12,2), nullable=True)
    vat_amount = Column(Numeric(12,2), nullable=True)
    total = Column(Numeric(12,2), nullable=False)

    created_at = Column(DateTime, nullable=True, server_default=func.now())

    customer = relationship("Customer", back_populates="daily_sales")