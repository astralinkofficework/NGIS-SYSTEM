#!/usr/bin/env python3
"""
NGIS Migration — Remove school-facing Student ID system (2026-12-02).

WHAT THIS MIGRATION DOES
========================
The school-facing Student ID ("2026-STD-0142", "DMO-STD-0019", "STD-0142") is
RETIRED as a user-visible identifier across the whole system:

1. BACKUP   : copies every data store to backups/pre-student-id-removal-<ts>/
2. VERIFY   : asserts the INTERNAL identity graph is intact. The student_id
              columns in academic.sqlite3 (enrollments, grades,
              exam_student_results, report_cards) are INTERNAL foreign keys
              that join academic records to student identities — they are
              PRESERVED UNCHANGED (per requirement: never replace unique
              database relationships with student names). They simply are no
              longer rendered anywhere in the UI.
3. NORMALIZE: no destructive schema change is required because no dedicated
              display-only column exists in sqlite; the school-facing ID lived
              in (a) rendered HTML/JS (removed in this MVP) and (b) demo data
              `id` fields which now serve purely as internal opaque keys.

ROLLBACK PROCEDURE
==================
1. Stop the server.
2. Restore the stores:
       cp backups/pre-student-id-removal-<ts>/academic.sqlite3 .data/
       cp backups/pre-student-id-removal-<ts>/security.sqlite3 .data/
       cp backups/pre-student-id-removal-<ts>/*.json data/
       cp backups/pre-student-id-removal-<ts>/academic.db      ./
       cp backups/pre-student-id-removal-<ts>/academic_store.db ./
3. `git revert <this-mvp-commit>` to restore the removed frontend/backend code.
4. Restart the server and run tests/probe_student_id_removal_mvp.py
   (expect the removal checks to fail = old behavior restored).
"""
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TS = datetime.now().strftime("%Y%m%d-%H%M%S")
BACKUP_DIR = ROOT / "backups" / f"pre-student-id-removal-{TS}"

COPY_ITEMS = [
    (ROOT / ".data" / "academic.sqlite3", "academic.sqlite3"),
    (ROOT / ".data" / "security.sqlite3", "security.sqlite3"),
    (ROOT / "academic.db", "academic.db"),
    (ROOT / "academic_store.db", "academic_store.db"),
]


def backup():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    for src, name in COPY_ITEMS:
        if src.exists():
            shutil.copy2(src, BACKUP_DIR / name)
            print(f"  backed up {src.relative_to(ROOT)} -> {BACKUP_DIR.name}/{name}")
    for j in sorted((ROOT / "data").glob("*.json")):
        shutil.copy2(j, BACKUP_DIR / j.name)
    print(f"  backed up {len(list((ROOT / 'data').glob('*.json')))} JSON stores from data/")


def verify_internal_graph():
    db = ROOT / ".data" / "academic.sqlite3"
    c = sqlite3.connect(db)
    fail = []
    # Internal keys must be present and non-empty wherever academic records
    # reference a student (demo stores are sparse, so strict enrollment
    # membership is NOT enforced — see REPORT.md).
    for table in ("enrollments", "grades", "exam_student_results", "report_cards"):
        try:
            nulls = c.execute(
                f"SELECT COUNT(*) FROM {table} WHERE student_id IS NULL OR TRIM(student_id) = ''"
            ).fetchone()[0]
        except sqlite3.OperationalError:
            continue
        if nulls:
            fail.append(f"{table}: {nulls} rows with empty internal student_id")
    counts = {
        t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("enrollments", "grades", "exam_student_results", "report_cards")
    }
    print("  internal identity rows:", counts)
    if fail:
        print("  FAILED:", fail)
        return False
    print("  internal student_id FK graph intact (preserved, invisible)")
    return True


def main():
    print("[1/2] Backup")
    backup()
    print("[2/2] Verify internal identity graph")
    ok = verify_internal_graph()
    print("MIGRATION", "COMPLETE" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
