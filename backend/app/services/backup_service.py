import base64
import gzip
import io
import logging
import sqlite3
import tempfile
from contextlib import contextmanager
from datetime import datetime, timedelta, time, timezone
from pathlib import Path
from typing import Iterator

import paramiko

from app.core.config import settings

NAME_FORMAT = "%Y-%m-%d_%H%M"
SUFFIX = ".db.gz"
CONNECT_TIMEOUT = 15

logger = logging.getLogger(__name__)
last_status = {"time": None, "ok": None, "message": None}


def load_host_key() -> paramiko.PKey:
    key_type, key_data = settings.backup_host_key.split()[:2]
    return paramiko.PKey.from_type_string(key_type, base64.b64decode(key_data))


@contextmanager
def open_sftp() -> Iterator[paramiko.SFTPClient]:
    if not settings.backup_enabled:
        raise RuntimeError("Yedekleme ayarlanmamış: .env dosyasında BACKUP_HOST / BACKUP_USER / BACKUP_HOST_KEY yok")
    if not settings.backup_key_path.exists():
        raise RuntimeError(f"Yedek anahtar dosyası bulunamadı: {settings.backup_key_path}")

    host_key = load_host_key()
    host_name = settings.backup_host if settings.backup_port == 22 else f"[{settings.backup_host}]:{settings.backup_port}"

    client = paramiko.SSHClient()
    client.get_host_keys().add(host_name, host_key.get_name(), host_key)
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    try:
        client.connect(
            settings.backup_host,
            port=settings.backup_port,
            username=settings.backup_user,
            key_filename=str(settings.backup_key_path),
            look_for_keys=False,
            allow_agent=False,
            timeout=CONNECT_TIMEOUT,
            banner_timeout=CONNECT_TIMEOUT,
            auth_timeout=CONNECT_TIMEOUT,
        )
        sftp = client.open_sftp()
        sftp.chdir(settings.backup_remote_dir)
        yield sftp
    finally:
        client.close()


def backup_file_name(taken_at: datetime) -> str:
    return f"{taken_at.strftime(NAME_FORMAT)}{SUFFIX}"


def parse_backup_time(file_name: str) -> datetime | None:
    if not file_name.endswith(SUFFIX):
        return None
    try:
        return datetime.strptime(file_name.removesuffix(SUFFIX), NAME_FORMAT)
    except ValueError:
        return None


def make_snapshot() -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        snapshot_path = Path(tmp) / "snapshot.db"
        source = sqlite3.connect(settings.database_path)
        target = sqlite3.connect(snapshot_path)
        try:
            source.backup(target)
        finally:
            target.close()
            source.close()
        return snapshot_path.read_bytes()


def local_backup() -> tuple[str, bytes]:
    name = f"veresiye_{backup_file_name(datetime.now())}"
    return name, gzip.compress(make_snapshot())


def list_backups(sftp: paramiko.SFTPClient) -> list[dict]:
    files = [
        {
            "name": attr.filename,
            "size_bytes": attr.st_size,
            "updated_at": datetime.fromtimestamp(attr.st_mtime, timezone.utc).isoformat(timespec="seconds"),
        }
        for attr in sftp.listdir_attr(".")
        if parse_backup_time(attr.filename) is not None
    ]
    return sorted(files, key=lambda file: file["name"], reverse=True)


def list_remote_backups() -> list[dict]:
    with open_sftp() as sftp:
        return list_backups(sftp)


def upload_backup(sftp: paramiko.SFTPClient, name: str, data: bytes) -> None:
    temp_name = f"{name}.part"
    sftp.putfo(io.BytesIO(data), temp_name, file_size=len(data), confirm=True)
    sftp.posix_rename(temp_name, name)


def delete_old_backups(sftp: paramiko.SFTPClient) -> list[str]:
    old = [file["name"] for file in list_backups(sftp)[settings.backup_keep_count:]]
    for name in old:
        sftp.remove(name)
    return old


def run_backup() -> dict:
    now = datetime.now()
    data = gzip.compress(make_snapshot())
    name = backup_file_name(now)

    with open_sftp() as sftp:
        upload_backup(sftp, name, data)
        deleted = delete_old_backups(sftp)
    return {"file": name, "size_bytes": len(data), "deleted": deleted}


def last_scheduled_time(now: datetime) -> datetime:
    today_slot = datetime.combine(now.date(), time(hour=settings.backup_hour))
    if now >= today_slot:
        return today_slot
    return today_slot - timedelta(days=1)


def latest_backup_time(files: list[dict]) -> datetime | None:
    times = [parse_backup_time(file["name"]) for file in files]
    return max(times) if times else None


def record_status(ok: bool, message: str) -> None:
    last_status.update({"time": datetime.now().isoformat(timespec="seconds"), "ok": ok, "message": message})


def backup_if_needed() -> None:
    try:
        latest = latest_backup_time(list_remote_backups())
        if latest is not None and latest >= last_scheduled_time(datetime.now()):
            return
        result = run_backup()
        record_status(True, f"{result['file']} yüklendi")
    except Exception as exc:
        logger.warning("Otomatik yedekleme başarısız oldu: %s", exc)
        record_status(False, str(exc))
