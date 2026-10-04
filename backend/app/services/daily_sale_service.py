from decimal import Decimal

from app.services.sale_service import calculate_line_totals


def calculate_daily_sale(kg: Decimal, unit_price: Decimal, vat_exempt: bool, vat_rate: Decimal) -> dict:
    rate = Decimal(0) if vat_exempt else vat_rate
    line = calculate_line_totals(kg, unit_price, rate)

    return {
        "subtotal": line["line_subtotal"],
        "vat_amount": line["line_vat"],
        "total": line["line_total"],
    }


def daily_sale_totals(payload) -> dict:
    if payload.is_invoiced:
        return {"subtotal": None, "vat_amount": None, "total": payload.total}
    return calculate_daily_sale(
        kg=payload.kg,
        unit_price=payload.unit_price,
        vat_exempt=payload.vat_exempt,
        vat_rate=payload.vat_rate
    )