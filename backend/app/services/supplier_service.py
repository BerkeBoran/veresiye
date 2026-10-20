from decimal import Decimal

from app.services.customer_service import in_period


def calculate_supplier_balance(supplier) -> dict:
    bas = supplier.opening_balance_date
    total_purchases = sum((purchase.total for purchase in supplier.purchases if in_period(purchase.purchase_date, bas)), Decimal(0))
    total_payments = sum((payment.amount for payment in supplier.payments if payment.direction == "out" and in_period(payment.payment_date, bas)), Decimal(0))
    opening_balance = supplier.opening_balance or Decimal(0)
    balance = opening_balance + total_purchases - total_payments

    return {
        "total_purchases": total_purchases.quantize(Decimal("0.01")),
        "total_payments": total_payments.quantize(Decimal("0.01")),
        "opening_balance": opening_balance.quantize(Decimal("0.01")),
        "balance": balance.quantize(Decimal("0.01")),
    }
