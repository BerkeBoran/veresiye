from sqlalchemy import Column, Integer, ForeignKey, Date, String, Numeric
from sqlalchemy.orm import relationship

from app.database import Base


class LegacyMovement(Base):
    __tablename__ = "legacy_movements"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id", name="fk_legacy_movements_customer_id"), nullable=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id", name="fk_legacy_movements_supplier_id"), nullable=True, index=True)

    movement_date = Column(Date, nullable=True)
    movement_time = Column(String, nullable=True)
    kind = Column(String, nullable=False)
    description = Column(String, nullable=True)
    debit = Column(Numeric(14,2), nullable=False, server_default="0")
    credit = Column(Numeric(14,2), nullable=False, server_default="0")

    customer = relationship("Customer", back_populates="legacy_movements")
    supplier = relationship("Supplier", back_populates="legacy_movements")

