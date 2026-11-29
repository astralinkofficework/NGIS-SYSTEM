"""Versioned Database Migration 001: Remove Attendance Module Schema.

Follows safe removal procedure:
1. Creates timestamped backup of .data/academic.sqlite3 in .data/backups/.
2. Tests migration on a temporary staging copy first.
3. Applies forward migration (drops idx_attendance_student_date, attendance table, and attendance audit events).
4. Verifies remaining tables and integrity.
"""
from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / ".data" / "academic.sqlite3"
BACKUP_DIR = ROOT / ".data" / "backups"


def apply_forward(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = OFF;")
    conn.execute("DROP INDEX IF EXISTS idx_attendance_student_date;")
    conn.execute("DROP TABLE IF EXISTS attendance;")
    conn.execute("DELETE FROM audit_events WHERE entity_type = 'attendance';")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def verify_integrity(db_file: Path) -> list[str]:
    conn = sqlite3.connect(db_file)
    try:
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Database integrity check failed: {integrity}")
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ).fetchall()
        ]
        if "attendance" in tables:
            raise RuntimeError("Migration failed: attendance table still exists")
        return tables
    finally:
        conn.close()


def run() -> None:
    if not DB_PATH.exists():
        print(f"No database at {DB_PATH}; nothing to migrate.")
        return

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = BACKUP_DIR / f"academic.sqlite3.pre_attendance_removal.{ts}.bak"
    shutil.copy2(DB_PATH, backup_path)
    print(f"Backup created: {backup_path}")

    # Test on staging copy first
    staging_path = BACKUP_DIR / f"academic.sqlite3.staging.{ts}.tmp"
    shutil.copy2(DB_PATH, staging_path)
    try:
        sconn = sqlite3.connect(staging_path)
        apply_forward(sconn)
        sconn.close()
        tables = verify_integrity(staging_path)
        print(f"Staging verification passed ({len(tables)} remaining tables).")
    finally:
        if staging_path.exists():
            staging_path.unlink()

    # Apply to workspace database
    conn = sqlite3.connect(DB_PATH)
    apply_forward(conn)
    conn.close()
    tables = verify_integrity(DB_PATH)
    print(f"Migration 001 applied to {DB_PATH}. Remaining tables: {tables}")


if __name__ == "__main__":
    run()
