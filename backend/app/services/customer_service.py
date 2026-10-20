from decimal import Decimal

TWO_PLACES = Decimal('0.01')


def in_period(islem_tarihi, baslangic) -> bool:
    if baslangic is None:
        return True
    return islem_tarihi is not None and islem_tarihi >= baslangic


def calculate_balance(customer) -> dict:
    bas = customer.opening_balance_date
    total_sales = sum((sale.total for sale in customer.sales if in_period(sale.sale_date, bas)), Decimal(0))
    total_payments = sum((payment.amount for payment in customer.payments if payment.direction == "in" and in_period(payment.payment_date, bas)), Decimal(0))
    total_shipments = sum((shipment.total for shipment in customer.shipments if in_period(shipment.shipment_date, bas)), Decimal(0))
    total_daily_sales = sum((daily.total for daily in customer.daily_sales if in_period(daily.sale_date, bas)), Decimal(0))
    opening_balance = customer.opening_balance or Decimal(0)
    balance = opening_balance + total_sales + total_shipments + total_daily_sales - total_payments

    return {
        "total_sales": total_sales.quantize(TWO_PLACES),
        "total_payments": total_payments.quantize(TWO_PLACES),
        "total_shipments": total_shipments.quantize(TWO_PLACES),
        "total_daily_sales": total_daily_sales.quantize(TWO_PLACES),
        "opening_balance": opening_balance.quantize(TWO_PLACES),
        "balance": balance.quantize(TWO_PLACES)
    }
