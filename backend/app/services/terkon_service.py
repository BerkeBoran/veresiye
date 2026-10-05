import re
import sqlite3
import tempfile
import zlib
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.legacy_movement import LegacyMovement
from app.models.supplier import Supplier

ENCODING = "cp1254"
MAIN_DB = "frm1.edb"
TWO_PLACES = Decimal('0.01')

@dataclass
class TerkonMovement:
    movement_date: date | None
    movement_time: str | None
    kind: str
    description: str | None
    debit: Decimal
    credit: Decimal


@dataclass
class TerkonAccount:
    name: str
    phone: str | None
    address: str | None
    tax_number: str | None
    email: str | None
    notes: str | None
    movements: list[TerkonMovement] = field(default_factory=list)

    @property
    def balance(self) -> Decimal:
        return sum((m.debit - m.credit for m in self.movements), Decimal(0))

    @property
    def is_customer(self) -> bool:
        if self.balance < 0:
            return True
        if self.balance > 0:
            return False

        sales = sum(1 for m in self.movements if m.kind.startswith("Alacak"))
        purchases = sum(1 for m in self.movements if m.kind.startswith("Borç"))
        return sales >= purchases


def backup_date(data: bytes) -> date | None:
    match = re.search(rb"Yedek Tarihi\s*=\s*(\d{1,2})\.(\d{1,2})\.(\d{4})", data[:400])
    if not match:
        return None
    day, month, year = (int(x) for x in match.groups())
    return date(year, month, day)


def extract_files(data: bytes) -> dict[str, bytes]:
    if b"EXABili" not in data[:64]:
        raise ValueError("Bu bir terkon yedek dosyası değil")

    files: dict[str, bytearray] = {}
    current = None
    pos = 0
    for match in re.finditer(rb"\x78[\x01\x5e\x9c\xda]", data):
        start = match.start()
        if start < pos:
            continue
        decompressor = zlib.decompressobj()
        try:
            chunk = decompressor.decompress(data[start:])
        except zlib.error:
            continue
        end = len(data) - len(decompressor.unused_data)
        if not chunk or end - start <= 8:
            continue
        names = re.findall(rb"[a-zA-Z]:\\[\x20-\x7e\x80-\xff]+?\.\w{2,4}", data[pos:start])
        if names:
            current = names[-1].decode(ENCODING).split("\\")[-1]
        if current:
            files.setdefault(current, bytearray()).extend(chunk)
        pos = end

    if MAIN_DB not in files:
        raise ValueError("Yedekte veresiye veritabanı (frm1.edb) bulunamadı.")
    return {name: bytes(content) for name, content in files.items()}

def _text(value) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(TWO_PLACES)


def _date(value) -> date | None:
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def read_accounts(db_bytes: bytes) -> list[TerkonAccount]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / MAIN_DB
        path.write_bytes(db_bytes)
        db = sqlite3.connect(path)
        db.text_factory = lambda b: b.decode(ENCODING, errors="replace")
        try:
            accounts: dict[int, TerkonAccount] = {}
            for row in db.execute(
                "SELECT ID, Unvan, Yetkili, Gsm, Tel, Adres, ilce, il, VergiDaire, VergiNo, EPosta, CNot FROM CariKart ORDER BY ID"
            ):
                (cari_id, unvan, yetkili, gsm, tel, adres, ilce, il, vergi_daire, vergi_no, eposta, cnot) = row
                address = ", ".join(x for x in (_text(adres), _text(ilce), _text(il)) if x) or None
                notes = "\n".join(x for x in (
                    _text(cnot),
                    f"Yetkili: {_text(yetkili)}" if _text(yetkili) else None,
                    f"Vergi dairesi: {_text(vergi_daire)}" if _text(vergi_daire) else None,
                    "Terkon'dan aktarıldı",
                ) if x)
                accounts[cari_id] = TerkonAccount(
                    name=_text(unvan) or f"Terkon cari #{cari_id}",
                    phone=_text(gsm) or _text(tel),
                    address=address,
                    tax_number=_text(vergi_no),
                    email=_text(eposta),
                    notes=notes,
                )
            for (cari_id, tarih, saat, tur, aciklama, borc, alacak) in db.execute(
                "SELECT CariKartID, Tarih, Saat, Tur, Aciklama, Borc, Alacak FROM Data ORDER BY Tarih, Saat, ID"
            ):
                account = accounts.get(cari_id)
                if account is None:
                    continue  # hiçbir cariye bağlı olmayan kayıt
                account.movements.append(TerkonMovement(
                    movement_date=_date(tarih),
                    movement_time=_text(saat),
                    kind=_text(tur) or "",
                    description=_text(aciklama),
                    debit=_money(borc),
                    credit=_money(alacak),
                ))
            return list(accounts.values())
        finally:
            db.close()


def parse_backup(data: bytes) -> tuple[date | None, list[TerkonAccount]]:
    files = extract_files(data)
    return backup_date(data), read_accounts(files[MAIN_DB])


def summarize(backup_day: date | None, accounts: list[TerkonAccount]) -> dict:
    customers = [a for a in accounts if a.is_customer]
    suppliers = [a for a in accounts if not a.is_customer]
    return {
        "backup_date": backup_day,
        "customer_count": len(customers),
        "supplier_count": len(suppliers),
        "movement_count": sum(len(a.movements) for a in accounts),
        "customers_receivable": -sum((a.balance for a in customers), Decimal(0)),
        "suppliers_payable": sum((a.balance for a in suppliers), Decimal(0)),
    }


def save_accounts(db: Session, backup_day: date | None, accounts: list[TerkonAccount]) -> None:
    for account in accounts:
        fields = {
            "name": account.name,
            "phone_number": account.phone,
            "address": account.address,
            "tax_number": account.tax_number,
            "email": account.email,
            "notes": account.notes,
            "opening_balance_date": backup_day,
        }
        if account.is_customer:
            owner = Customer(**fields, opening_balance=-account.balance)
        else:
            owner = Supplier(**fields, opening_balance=account.balance)
        owner.legacy_movements = [
            LegacyMovement(
                movement_date=m.movement_date,
                movement_time=m.movement_time,
                kind=m.kind,
                description=m.description,
                debit=m.debit,
                credit=m.credit,
            )
            for m in account.movements
        ]
        db.add(owner)