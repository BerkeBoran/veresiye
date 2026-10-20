from datetime import date

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.supplier import Supplier
from app.services.customer_service import calculate_balance
from app.services.supplier_service import calculate_supplier_balance


def yil_devri(db: Session, devir_tarihi: date) -> dict:
    musteri = 0
    for customer in db.query(Customer).all():
        kapanis = calculate_balance(customer)["balance"]
        customer.opening_balance = kapanis
        customer.opening_balance_date = devir_tarihi
        musteri += 1

    tedarikci = 0
    for supplier in db.query(Supplier).all():
        kapanis = calculate_supplier_balance(supplier)["balance"]
        supplier.opening_balance = kapanis
        supplier.opening_balance_date = devir_tarihi
        tedarikci += 1

    db.commit()
    return {
        "devir_tarihi": devir_tarihi.isoformat(),
        "musteri": musteri,
        "tedarikci": tedarikci,
    }
