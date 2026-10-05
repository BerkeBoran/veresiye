from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class LegacyMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    movement_date: date | None
    movement_time: str | None
    kind: str
    description: str | None
    debit: Decimal
    credit: Decimal