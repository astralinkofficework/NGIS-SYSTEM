"""
NGIS School Management System — Confidential Incident Reports & Timeline API
===========================================================================
Private Teacher-to-Principal (and authorized School Administration oversight)
incident reporting workflow backed by persistent SQLite storage and private
attachment storage under `.data/incident_storage/`.

Security & Privacy Guarantees:
- Strictly enforces authenticated roles; students, parents, and staff receive 403.
- Teachers only view/create/undo their own submitted reports.
- Assigned Principals only view/manage standard reports routed to them.
- Escalated reports involving the assigned Principal route confidentially to
  authorized School Administration oversight (SUPER_ADMIN) and are hidden from
  the named Principal.
- Attachments live outside static web roots and require per-report authorization.
- Every state change records real timestamps, event timeline history, private
  notifications, and immutable audit entries via academic_store.audit.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from flask import Blueprint, jsonify, request, send_file

import academic_store as ACADEMIC

incident_bp = Blueprint("incident_reports", __name__)

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / ".data"
DB_PATH = Path(os.environ.get("NGIS_ACADEMIC_DB", str(DATA_DIR / "academic.sqlite3")))
STORAGE_ROOT = Path(os.environ.get("NGIS_INCIDENT_STORAGE", str(DATA_DIR / "incident_storage")))

_LOCK = threading.RLock()

UNDO_WINDOW_SECONDS = 5.0
UNDO_GRACE_SECONDS = 2.0
MAX_ATTACHMENTS_PER_REPORT = 5
MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTS = {"pdf", "png", "jpg", "jpeg", "webp", "docx", "txt"}
MIME_BY_EXT = {
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain; charset=utf-8",
}

CATEGORIES = [
    {"key": "student_behavior", "label": "Student Behavior", "icon": "users"},
    {"key": "student_welfare", "label": "Student Welfare", "icon": "heart"},
    {"key": "bullying_harassment", "label": "Bullying or Harassment", "icon": "alertOctagon"},
    {"key": "classroom_incidents", "label": "Classroom Incidents", "icon": "classes"},
    {"key": "academic_concerns", "label": "Academic Concerns", "icon": "book"},
    {"key": "safety_security", "label": "Safety and Security", "icon": "shieldExclamation"},
    {"key": "staff_concerns", "label": "Staff Concerns", "icon": "briefcase"},
    {"key": "facilities_equipment", "label": "Facilities and Equipment", "icon": "wrench"},
    {"key": "other", "label": "Other", "icon": "flag"},
]
CATEGORY_MAP = {c["key"]: c for c in CATEGORIES}

PRIORITIES = ("low", "normal", "high", "urgent")
PRIORITY_LABELS = {
    "low": "Low",
    "normal": "Normal",
    "high": "High",
    "urgent": "Urgent",
}

STATUSES = ("submitted", "acknowledged", "under_review", "resolved")
STATUS_LABELS = {
    "submitted": "Submitted",
    "acknowledged": "Acknowledged",
    "under_review": "Under Review",
    "resolved": "Resolved",
    "withdrawn": "Withdrawn",
}

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS incident_reports (
  id TEXT PRIMARY KEY,
  reference_code TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  category TEXT NOT NULL,
  priority TEXT NOT NULL,
  incident_at TEXT NOT NULL,
  involved_subject TEXT NOT NULL DEFAULT '',
  description TEXT NOT NULL,
  teacher_id TEXT NOT NULL,
  teacher_name TEXT NOT NULL,
  teacher_email TEXT NOT NULL DEFAULT '',
  campus TEXT NOT NULL DEFAULT '',
  department TEXT NOT NULL DEFAULT '',
  assigned_principal_id TEXT NOT NULL,
  assigned_principal_name TEXT NOT NULL,
  assigned_principal_email TEXT NOT NULL DEFAULT '',
  routing_target TEXT NOT NULL DEFAULT 'principal',
  status TEXT NOT NULL DEFAULT 'submitted',
  submitted_at TEXT NOT NULL,
  acknowledged_at TEXT NOT NULL DEFAULT '',
  under_review_at TEXT NOT NULL DEFAULT '',
  resolved_at TEXT NOT NULL DEFAULT '',
  withdrawn_at TEXT NOT NULL DEFAULT '',
  updated_at TEXT NOT NULL,
  submission_token TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_inc_teacher ON incident_reports(teacher_id, status, submitted_at DESC);
CREATE INDEX IF NOT EXISTS idx_inc_principal ON incident_reports(assigned_principal_id, routing_target, status, submitted_at DESC);

CREATE TABLE IF NOT EXISTS incident_attachments (
  id TEXT PRIMARY KEY,
  incident_id TEXT NOT NULL REFERENCES incident_reports(id) ON DELETE CASCADE,
  stored_name TEXT NOT NULL,
  original_name TEXT NOT NULL,
  mime_type TEXT NOT NULL,
  size_bytes INTEGER NOT NULL,
  uploaded_by TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_inc_att_report ON incident_attachments(incident_id);

CREATE TABLE IF NOT EXISTS incident_events (
  id TEXT PRIMARY KEY,
  incident_id TEXT NOT NULL REFERENCES incident_reports(id) ON DELETE CASCADE,
  event_type TEXT NOT NULL,
  actor_id TEXT NOT NULL,
  actor_name TEXT NOT NULL,
  actor_role TEXT NOT NULL,
  message TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_inc_ev_report ON incident_events(incident_id, created_at ASC);

CREATE TABLE IF NOT EXISTS incident_undo_ops (
  incident_id TEXT PRIMARY KEY REFERENCES incident_reports(id) ON DELETE CASCADE,
  teacher_id TEXT NOT NULL,
  expires_at REAL NOT NULL,
  created_at TEXT NOT NULL,
  consumed INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS incident_notifications (
  id TEXT PRIMARY KEY,
  incident_id TEXT NOT NULL,
  recipient_id TEXT NOT NULL,
  recipient_email TEXT NOT NULL DEFAULT '',
  recipient_role TEXT NOT NULL,
  title TEXT NOT NULL,
  message TEXT NOT NULL,
  is_read INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_inc_notif_recip ON incident_notifications(recipient_id, recipient_role, created_at DESC);

CREATE TABLE IF NOT EXISTS incident_meta (
  meta_key TEXT PRIMARY KEY,
  meta_value TEXT NOT NULL
);
"""


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _now_iso() -> str:
    return _now_utc().replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def _read_json(rel_path: str, fallback: Any) -> Any:
    p = ROOT / rel_path
    try:
        if p.exists():
            with open(p, "r", encoding="utf-8") as fh:
                return json.load(fh)
    except Exception:
        pass
    return fallback


def _normalise_role(value: Any) -> str:
    r = str(value or "").strip().lower()
    if r in ("super_admin", "super-admin"):
        return "superadmin"
    if r == "editor":
        return "admin"
    return r


def _srv():
    import sys
    if "server" in sys.modules:
        return sys.modules["server"]
    return None


def _identity_accounts() -> list[dict[str, Any]]:
    data = _read_json("data/user_accounts.json", {})
    accs = data.get("accounts", []) if isinstance(data, dict) else []
    return [a for a in accs if isinstance(a, dict)]


def _account_to_actor(acc: dict[str, Any]) -> dict[str, Any]:
    role = _normalise_role(acc.get("role") or acc.get("display_role"))
    person_id = str(acc.get("person_id") or acc.get("id") or "").strip()
    return {
        "id": person_id or str(acc.get("id") or ""),
        "account_id": str(acc.get("id") or ""),
        "role": role,
        "name": str(acc.get("name") or person_id or "NGIS User").strip(),
        "email": str(acc.get("email") or acc.get("username") or "").strip().lower(),
        "campus": str(acc.get("campus") or "").strip(),
        "department": str(acc.get("department") or "").strip(),
        "assignment": str(acc.get("assignment") or "").strip(),
        "status": str(acc.get("status") or "active").strip().lower(),
    }


def _resolve_by_identifier(ident: str) -> dict[str, Any] | None:
    key = str(ident or "").strip().lower()
    if not key:
        return None
    for acc in _identity_accounts():
        for field in (acc.get("email"), acc.get("username"), acc.get("person_id"), acc.get("id")):
            if field and str(field).strip().lower() == key:
                return _account_to_actor(acc)
    return None


def _resolve_actor(req) -> dict[str, Any] | None:
    """Resolve authenticated actor from Bearer token / X-Actor / ngis_actor cookie.
    Never defaults anonymously to a privileged role.
    """
    auth_h = (req.headers.get("Authorization") or "").strip()
    token = auth_h[7:].strip() if auth_h.startswith("Bearer ") else ""

    if token.startswith("um-session-"):
        try:
            from user_management_api import resolve_store_session
            user = resolve_store_session(token[len("um-session-"):])
            if user:
                by_id = _resolve_by_identifier(user.get("email") or user.get("id") or "")
                if by_id:
                    return by_id
                return {
                    "id": str(user.get("id") or ""),
                    "account_id": "",
                    "role": _normalise_role(user.get("role")),
                    "name": str(user.get("name") or "NGIS User"),
                    "email": str(user.get("email") or "").lower(),
                    "campus": "",
                    "department": "",
                    "assignment": "",
                    "status": "active",
                }
        except Exception:
            pass
        return None

    token_role = ""
    if token.startswith("mock-jwt-token-"):
        token_role = _normalise_role(token[len("mock-jwt-token-"):])

    explicit_ident = (
        req.headers.get("X-Actor")
        or req.cookies.get("ngis_actor")
        or ""
    ).strip()

    if explicit_ident:
        resolved = _resolve_by_identifier(explicit_ident)
        if resolved:
            if resolved.get("status") not in ("active", ""):
                return None
            # If an explicit Bearer role token is also present and disagrees
            # (e.g. student Bearer token + spoofed X-Actor), enforce token role.
            if token_role and resolved["role"] != token_role:
                token_resolved = _resolve_by_identifier(f"{token_role}@ngis.edu.kh")
                return token_resolved
            return resolved

    if token_role:
        resolved = _resolve_by_identifier(f"{token_role}@ngis.edu.kh")
        if resolved:
            return resolved
        fallback_names = {
            "teacher": ("TCH-2024-042", "Dr. Sarah Jenkins", "Sensok", "Mathematics"),
            "principal": ("PRN-2024-002", "Dr. Ly Bunheng", "Sensok & TK", ""),
            "superadmin": ("USR-001", "Mr. Heng Samnang", "All campuses", "Administration"),
            "admin": ("ADM-2024-001", "Sok Panha Heng", "All campuses", "Administration"),
            "student": ("2026-STD-0142", "Nrinphouneta Hok", "Sensok", ""),
            "staff": ("STF-2024-018", "Chanthou Meas", "Sensok", "Campus Operations"),
            "parent": ("PAR-2024-118", "Chan Dara Vuth", "Sensok", ""),
        }
        if token_role in fallback_names:
            fid, fname, fcamp, fdept = fallback_names[token_role]
            return {
                "id": fid,
                "account_id": fid,
                "role": token_role,
                "name": fname,
                "email": f"{token_role}@ngis.edu.kh",
                "campus": fcamp,
                "department": fdept,
                "assignment": "",
                "status": "active",
            }
    return None


def _campus_matches(principal_campus: str, teacher_campus: str) -> bool:
    pc = str(principal_campus or "").strip().lower()
    tc = str(teacher_campus or "").strip().lower()
    if not pc or not tc:
        return True
    if "all" in pc:
        return True
    if pc == tc or tc in pc or pc in tc:
        return True
    if ("sensok" in pc or "sen sok" in pc) and ("sensok" in tc or "sen sok" in tc):
        return True
    if ("tk" in pc or "tuol kork" in pc) and ("tk" in tc or "tuol kork" in tc):
        return True
    return False


def _resolve_assigned_principal(teacher: dict[str, Any]) -> dict[str, str]:
    """Automatically resolve the authorized Principal for the teacher's campus."""
    t_campus = str(teacher.get("campus") or "Sensok").strip()
    accounts = [
        _account_to_actor(a)
        for a in _identity_accounts()
        if _normalise_role(a.get("role")) == "principal"
        and str(a.get("status") or "active").lower() == "active"
    ]

    # 1. Check school_configuration.json campus -> principal name mapping
    cfg = _read_json("data/system_configuration.json", {})
    for camp in (cfg.get("campuses") or []):
        if not isinstance(camp, dict):
            continue
        cname = str(camp.get("name") or "")
        ccode = str(camp.get("code") or "")
        if _campus_matches(cname, t_campus) or _campus_matches(ccode, t_campus):
            pname = str(camp.get("principal") or "").strip().lower()
            matched = next((p for p in accounts if p["name"].lower() == pname), None)
            if matched:
                return {
                    "id": matched["id"],
                    "name": matched["name"],
                    "email": matched["email"],
                    "campus": matched["campus"] or cname,
                }

    # 2. Match active PRINCIPAL account by campus
    for p in accounts:
        if _campus_matches(p.get("campus", ""), t_campus):
            return {
                "id": p["id"],
                "name": p["name"],
                "email": p["email"],
                "campus": p["campus"] or t_campus,
            }

    # 3. Fallback to primary campus principal
    if accounts:
        p = accounts[0]
        return {
            "id": p["id"],
            "name": p["name"],
            "email": p["email"],
            "campus": p["campus"] or t_campus,
        }

    return {
        "id": "PRN-2024-002",
        "name": "Dr. Ly Bunheng",
        "email": "principal@ngis.edu.kh",
        "campus": "Sensok & TK",
    }


def _resolve_escalation_recipient() -> dict[str, str]:
    """Alternative authorized oversight route for concerns involving the Principal."""
    for a in _identity_accounts():
        if _normalise_role(a.get("role")) == "superadmin" and str(a.get("status") or "active").lower() == "active":
            act = _account_to_actor(a)
            return {
                "id": act["id"],
                "name": act["name"],
                "email": act["email"],
                "role_label": "School Administration Oversight",
            }
    return {
        "id": "USR-001",
        "name": "Mr. Heng Samnang",
        "email": "admin@ngis.edu.kh",
        "role_label": "School Administration Oversight",
    }


def _urgent_safety_contact() -> dict[str, str]:
    cfg = _read_json("data/system_configuration.json", {})
    school_info = cfg.get("school_info") if isinstance(cfg, dict) else {}
    phone = (school_info or {}).get("phone") or "+855 23 888 777"
    return {
        "phone": phone,
        "label": f"Campus Security & Principal's Office ({phone})",
    }


def _enrich_teacher_profile(actor: dict[str, Any]) -> dict[str, Any]:
    """Fill campus/department/classes from teachers_overlay.json or server DB if missing."""
    enriched = dict(actor)
    if not enriched.get("campus") or not enriched.get("department"):
        overlay = _read_json("data/teachers_overlay.json", [])
        if isinstance(overlay, list):
            for t in overlay:
                if not isinstance(t, dict):
                    continue
                if str(t.get("id") or "") == enriched["id"] or str(t.get("email") or "").lower() == enriched.get("email", ""):
                    enriched["campus"] = enriched.get("campus") or str(t.get("campus") or "")
                    enriched["department"] = enriched.get("department") or str(t.get("department") or "")
                    break
    if not enriched.get("campus"):
        enriched["campus"] = "Sensok"
    if not enriched.get("department"):
        enriched["department"] = "General Faculty"
    return enriched


def _involvement_suggestions(conn: sqlite3.Connection, actor: dict[str, Any]) -> list[str]:
    suggestions: list[str] = []
    seen: set[str] = set()

    def add_item(val: str) -> None:
        v = str(val or "").strip()
        if v and v not in seen:
            seen.add(v)
            suggestions.append(v)

    # Assigned classes from actor record
    for part in str(actor.get("assignment") or "").split(","):
        p = part.strip()
        if p:
            add_item(f"Grade {p}" if not p.lower().startswith("grade") else p)

    # SQLite teacher_assignments + enrolled students
    try:
        rows = conn.execute(
            "SELECT DISTINCT class_id, grade FROM teacher_assignments WHERE teacher_id=? AND (status='active' OR status='' OR status IS NULL)",
            (actor["id"],),
        ).fetchall()
        class_ids = []
        for r in rows:
            cid = str(r["class_id"] or "").strip()
            grade = str(r["grade"] or "").strip()
            if grade:
                add_item(grade if grade.lower().startswith("grade") else f"Grade {grade}")
            elif cid:
                add_item(cid)
            if cid:
                class_ids.append(cid)
    except Exception:
        pass

    # Server DB students if available
    srv = _srv()
    if srv and hasattr(srv, "DB"):
        for st in (srv.DB.get("students") or []):
            if isinstance(st, dict) and st.get("name"):
                cls = st.get("class") or ""
                add_item(f"{st['name']} (Grade {cls})" if cls else st["name"])
    return suggestions[:60]


def _next_reference_code(conn: sqlite3.Connection) -> str:
    year = _now_utc().year
    prefix = f"INC-{year}-"
    row = conn.execute(
        "SELECT reference_code FROM incident_reports WHERE reference_code LIKE ? ORDER BY reference_code DESC LIMIT 1",
        (prefix + "%",),
    ).fetchone()
    seq = 101
    if row:
        m = re.search(r"(\d+)$", row["reference_code"] or "")
        if m:
            seq = int(m.group(1)) + 1
    return f"{prefix}{seq:04d}"


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def _create_notification(
    conn: sqlite3.Connection,
    incident_id: str,
    recipient_id: str,
    recipient_email: str,
    recipient_role: str,
    title: str,
    message: str,
) -> None:
    nid = f"incn-{uuid.uuid4().hex[:12]}"
    now_iso = _now_iso()
    conn.execute(
        """
        INSERT INTO incident_notifications
          (id, incident_id, recipient_id, recipient_email, recipient_role, title, message, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (nid, incident_id, recipient_id, recipient_email, recipient_role, title, message, now_iso),
    )

    # Also push to server in-memory notifications feed if loaded, strictly flagged confidential
    srv = _srv()
    if srv and hasattr(srv, "DB") and isinstance(srv.DB.get("notifications"), list):
        next_int = max((int(n.get("id") or 0) for n in srv.DB["notifications"]), default=0) + 1
        srv.DB["notifications"].insert(0, {
            "id": next_int,
            "userId": recipient_id,
            "targetEmail": recipient_email,
            "targetRole": recipient_role,
            "confidential": True,
            "incidentId": incident_id,
            "type": "incident",
            "title": title,
            "message": message,
            "read": False,
            "date": now_iso[:10],
            "createdAt": now_iso,
            "href": "pages/principal/principal-incident-reports.html" if recipient_role in ("principal", "superadmin") else "pages/teacher/teacher-incident-reports.html",
        })


def _remove_submission_notification(conn: sqlite3.Connection, incident_id: str) -> None:
    conn.execute("DELETE FROM incident_notifications WHERE incident_id=?", (incident_id,))
    srv = _srv()
    if srv and hasattr(srv, "DB") and isinstance(srv.DB.get("notifications"), list):
        srv.DB["notifications"][:] = [
            n for n in srv.DB["notifications"] if n.get("incidentId") != incident_id
        ]


def _record_event(
    conn: sqlite3.Connection,
    incident_id: str,
    event_type: str,
    actor: dict[str, Any],
    message: str = "",
    created_at: str | None = None,
) -> None:
    eid = f"iev-{uuid.uuid4().hex[:12]}"
    conn.execute(
        """
        INSERT INTO incident_events
          (id, incident_id, event_type, actor_id, actor_name, actor_role, message, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            eid,
            incident_id,
            event_type,
            actor["id"],
            actor["name"],
            actor["role"],
            message,
            created_at or _now_iso(),
        ),
    )


def _serialize_report(conn: sqlite3.Connection, row: sqlite3.Row, include_details: bool = True) -> dict[str, Any]:
    d = dict(row)
    cat = CATEGORY_MAP.get(d["category"], {"key": d["category"], "label": d["category"].replace("_", " ").title(), "icon": "flag"})
    inc_id = d["id"]

    atts = []
    att_rows = conn.execute(
        "SELECT id, original_name, mime_type, size_bytes, created_at FROM incident_attachments WHERE incident_id=? ORDER BY created_at ASC",
        (inc_id,),
    ).fetchall()
    for a in att_rows:
        ext = a["original_name"].rsplit(".", 1)[-1].lower() if "." in a["original_name"] else ""
        is_img = ext in ("png", "jpg", "jpeg", "webp")
        atts.append({
            "id": a["id"],
            "name": a["original_name"],
            "mime_type": a["mime_type"],
            "size_bytes": a["size_bytes"],
            "size_label": _format_size(int(a["size_bytes"] or 0)),
            "is_image": is_img,
            "is_pdf": ext == "pdf",
            "preview_url": f"/api/incidents/{inc_id}/attachments/{a['id']}",
            "download_url": f"/api/incidents/{inc_id}/attachments/{a['id']}?download=1",
            "created_at": a["created_at"],
        })

    events = []
    if include_details:
        ev_rows = conn.execute(
            "SELECT id, event_type, actor_id, actor_name, actor_role, message, created_at FROM incident_events WHERE incident_id=? ORDER BY created_at ASC, rowid ASC",
            (inc_id,),
        ).fetchall()
        for e in ev_rows:
            events.append({
                "id": e["id"],
                "event_type": e["event_type"],
                "actor_id": e["actor_id"],
                "actor_name": e["actor_name"],
                "actor_role": e["actor_role"],
                "message": e["message"],
                "created_at": e["created_at"],
            })

    undo_row = conn.execute(
        "SELECT expires_at, consumed FROM incident_undo_ops WHERE incident_id=?",
        (inc_id,),
    ).fetchone()
    can_undo = bool(
        undo_row
        and int(undo_row["consumed"] or 0) == 0
        and time.time() <= float(undo_row["expires_at"] or 0)
        and d["status"] == "submitted"
        and not d["acknowledged_at"]
        and not d["under_review_at"]
        and not d["resolved_at"]
    )

    return {
        "id": inc_id,
        "reference_code": d["reference_code"],
        "title": d["title"],
        "category": d["category"],
        "category_label": cat["label"],
        "category_icon": cat["icon"],
        "priority": d["priority"],
        "priority_label": PRIORITY_LABELS.get(d["priority"], d["priority"].title()),
        "incident_at": d["incident_at"],
        "involved_subject": d["involved_subject"],
        "description": d["description"],
        "teacher_id": d["teacher_id"],
        "teacher_name": d["teacher_name"],
        "teacher_email": d["teacher_email"],
        "campus": d["campus"],
        "department": d["department"],
        "assigned_principal_id": d["assigned_principal_id"],
        "assigned_principal_name": d["assigned_principal_name"],
        "assigned_principal_email": d["assigned_principal_email"],
        "routing_target": d["routing_target"],
        "status": d["status"],
        "status_label": STATUS_LABELS.get(d["status"], d["status"].replace("_", " ").title()),
        "submitted_at": d["submitted_at"],
        "acknowledged_at": d["acknowledged_at"],
        "under_review_at": d["under_review_at"],
        "resolved_at": d["resolved_at"],
        "updated_at": d["updated_at"],
        "attachments_count": len(atts),
        "attachments": atts,
        "events": events,
        "can_undo": can_undo,
    }


def _can_access_report(actor: dict[str, Any], row: sqlite3.Row) -> bool:
    role = actor["role"]
    if role in ("student", "parent", "staff"):
        return False
    if row["status"] == "withdrawn":
        return False
    if role == "teacher":
        return (
            row["teacher_id"] == actor["id"]
            or (actor.get("email") and row["teacher_email"].lower() == actor["email"].lower())
        )
    if role == "principal":
        # Confidentiality guard: escalated reports targeting the Principal
        # are NEVER visible to the Principal.
        if row["routing_target"] != "principal":
            return False
        return (
            row["assigned_principal_id"] == actor["id"]
            or (actor.get("email") and row["assigned_principal_email"].lower() == actor["email"].lower())
            or _campus_matches(actor.get("campus", ""), row["campus"])
        )
    if role == "superadmin":
        # Super Admin oversees escalated reports (and may inspect oversight route)
        return row["routing_target"] == "superadmin" or row["assigned_principal_id"] == actor["id"]
    return False


def _validate_attachment_bytes(ext: str, raw: bytes) -> str | None:
    if not raw:
        return "Attachment file is empty."
    if len(raw) > MAX_ATTACHMENT_BYTES:
        return "Attachment exceeds the 10 MB size limit."
    if ext == "pdf" and not raw.lstrip().startswith(b"%PDF-"):
        return "Invalid PDF file signature."
    if ext == "png" and not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "Invalid PNG file signature."
    if ext in ("jpg", "jpeg") and not raw.startswith(b"\xff\xd8\xff"):
        return "Invalid JPEG file signature."
    if ext == "webp" and not (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"):
        return "Invalid WebP file signature."
    if ext == "docx" and not raw.startswith(b"PK\x03\x04"):
        return "Invalid DOCX file signature."
    return None


def _seed_initial_records(conn: sqlite3.Connection) -> None:
    """Seed realistic initial database records once on first startup so the
    timeline is immediately populated from real SQLite rows without any
    hardcoded frontend arrays.
    """
    flag = conn.execute(
        "SELECT meta_value FROM incident_meta WHERE meta_key='seeded_v1'"
    ).fetchone()
    if flag:
        return

    existing = conn.execute("SELECT COUNT(*) FROM incident_reports").fetchone()[0]
    if existing > 0:
        conn.execute("INSERT OR REPLACE INTO incident_meta(meta_key, meta_value) VALUES ('seeded_v1', '1')")
        return

    now = _now_utc()
    today_sub = (now - timedelta(hours=2)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    today_inc = (now - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M")

    yest = now - timedelta(days=1)
    yest_sub = yest.replace(hour=9, minute=15, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    yest_ack = yest.replace(hour=10, minute=5, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    yest_rev = yest.replace(hour=11, minute=20, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    yest_resp = yest.replace(hour=14, minute=10, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    yest_inc = yest.strftime("%Y-%m-%dT08:45")

    prev = now - timedelta(days=3)
    prev_sub = prev.replace(hour=8, minute=30, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    prev_ack = prev.replace(hour=9, minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    prev_rev = prev.replace(hour=9, minute=35, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    prev_res = prev.replace(hour=15, minute=40, second=0, microsecond=0).isoformat().replace("+00:00", "Z")
    prev_inc = prev.strftime("%Y-%m-%dT08:10")

    seeds = [
        {
            "id": "inc-seed-0103",
            "reference_code": "INC-2026-0103",
            "title": "Repeated classroom disruption during Calculus period",
            "category": "classroom_incidents",
            "priority": "high",
            "incident_at": today_inc,
            "involved_subject": "Grade 10A",
            "description": (
                "Two students repeatedly interrupted group problem-solving during Period 2 Calculus despite verbal redirection. "
                "Lesson pacing was paused for 10 minutes to restore focus. Requesting Principal guidance on parent outreach."
            ),
            "teacher_id": "TCH-2024-042",
            "teacher_name": "Dr. Sarah Jenkins",
            "teacher_email": "teacher@ngis.edu.kh",
            "campus": "Sensok",
            "department": "Mathematics",
            "assigned_principal_id": "PRN-2024-002",
            "assigned_principal_name": "Dr. Ly Bunheng",
            "assigned_principal_email": "principal@ngis.edu.kh",
            "routing_target": "principal",
            "status": "submitted",
            "submitted_at": today_sub,
            "acknowledged_at": "",
            "under_review_at": "",
            "resolved_at": "",
            "updated_at": today_sub,
            "events": [
                ("submitted", "TCH-2024-042", "Dr. Sarah Jenkins", "teacher", "Confidential incident report submitted to Dr. Ly Bunheng.", today_sub),
            ],
        },
        {
            "id": "inc-seed-0102",
            "reference_code": "INC-2026-0102",
            "title": "Student welfare concern — sudden drop in engagement and fatigue",
            "category": "student_welfare",
            "priority": "urgent",
            "incident_at": yest_inc,
            "involved_subject": "Virak Heng (Grade 10A)",
            "description": (
                "Student appeared visibly exhausted and withdrawn throughout morning homeroom and Mathematics lab. "
                "Asked privately if everything was alright; student indicated difficulty sleeping due to family stress. "
                "Flagging for confidential counselor and Principal follow-up."
            ),
            "teacher_id": "TCH-2024-042",
            "teacher_name": "Dr. Sarah Jenkins",
            "teacher_email": "teacher@ngis.edu.kh",
            "campus": "Sensok",
            "department": "Mathematics",
            "assigned_principal_id": "PRN-2024-002",
            "assigned_principal_name": "Dr. Ly Bunheng",
            "assigned_principal_email": "principal@ngis.edu.kh",
            "routing_target": "principal",
            "status": "under_review",
            "submitted_at": yest_sub,
            "acknowledged_at": yest_ack,
            "under_review_at": yest_rev,
            "resolved_at": "",
            "updated_at": yest_resp,
            "events": [
                ("submitted", "TCH-2024-042", "Dr. Sarah Jenkins", "teacher", "Confidential incident report submitted to Dr. Ly Bunheng.", yest_sub),
                ("acknowledged", "PRN-2024-002", "Dr. Ly Bunheng", "principal", "Received and prioritized for student welfare check.", yest_ack),
                ("review_started", "PRN-2024-002", "Dr. Ly Bunheng", "principal", "Started confidential review with Student Support.", yest_rev),
                ("response_added", "PRN-2024-002", "Dr. Ly Bunheng", "principal", "School counselor is meeting with the student this afternoon; I will update once guardian contact is confirmed.", yest_resp),
            ],
        },
        {
            "id": "inc-seed-0101",
            "reference_code": "INC-2026-0101",
            "title": "Lab Room 302 emergency eye-wash valve leak",
            "category": "facilities_equipment",
            "priority": "normal",
            "incident_at": prev_inc,
            "involved_subject": "Science Wing · Room 302",
            "description": (
                "Noticed slow water seepage around the emergency eye-wash station valve prior to Period 1. "
                "Placed caution cones and notified floor staff; requesting maintenance sign-off before next wet lab."
            ),
            "teacher_id": "TCH-2024-042",
            "teacher_name": "Dr. Sarah Jenkins",
            "teacher_email": "teacher@ngis.edu.kh",
            "campus": "Sensok",
            "department": "Mathematics",
            "assigned_principal_id": "PRN-2024-002",
            "assigned_principal_name": "Dr. Ly Bunheng",
            "assigned_principal_email": "principal@ngis.edu.kh",
            "routing_target": "principal",
            "status": "resolved",
            "submitted_at": prev_sub,
            "acknowledged_at": prev_ack,
            "under_review_at": prev_rev,
            "resolved_at": prev_res,
            "updated_at": prev_res,
            "events": [
                ("submitted", "TCH-2024-042", "Dr. Sarah Jenkins", "teacher", "Confidential incident report submitted to Dr. Ly Bunheng.", prev_sub),
                ("acknowledged", "PRN-2024-002", "Dr. Ly Bunheng", "principal", "Dispatched campus facilities team to inspect Room 302.", prev_ack),
                ("review_started", "PRN-2024-002", "Dr. Ly Bunheng", "principal", "Facilities assessment underway.", prev_rev),
                ("resolved", "PRN-2024-002", "Dr. Ly Bunheng", "principal", "Valve gasket replaced and pressure-tested by Facilities. Room 302 cleared for lab use.", prev_res),
            ],
        },
    ]

    for s in seeds:
        conn.execute(
            """
            INSERT INTO incident_reports (
              id, reference_code, title, category, priority, incident_at, involved_subject,
              description, teacher_id, teacher_name, teacher_email, campus, department,
              assigned_principal_id, assigned_principal_name, assigned_principal_email,
              routing_target, status, submitted_at, acknowledged_at, under_review_at,
              resolved_at, withdrawn_at, updated_at, submission_token
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, '')
            """,
            (
                s["id"], s["reference_code"], s["title"], s["category"], s["priority"],
                s["incident_at"], s["involved_subject"], s["description"],
                s["teacher_id"], s["teacher_name"], s["teacher_email"],
                s["campus"], s["department"], s["assigned_principal_id"],
                s["assigned_principal_name"], s["assigned_principal_email"],
                s["routing_target"], s["status"], s["submitted_at"],
                s["acknowledged_at"], s["under_review_at"], s["resolved_at"],
                s["updated_at"],
            ),
        )
        for idx, ev in enumerate(s["events"]):
            conn.execute(
                """
                INSERT INTO incident_events
                  (id, incident_id, event_type, actor_id, actor_name, actor_role, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (f"iev-seed-{s['id'][-4:]}-{idx+1}", s["id"], ev[0], ev[1], ev[2], ev[3], ev[4], ev[5]),
            )

    conn.execute("INSERT OR REPLACE INTO incident_meta(meta_key, meta_value) VALUES ('seeded_v1', '1')")


def init_incident_schema() -> None:
    with _LOCK:
        conn = _conn()
        try:
            conn.executescript(SCHEMA_SQL)
            _seed_initial_records(conn)
            conn.commit()
        finally:
            conn.close()


# ── ROUTES ───────────────────────────────────────────────────────────────────

@incident_bp.route("/api/incidents/context", methods=["GET"])
def incident_context():
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    if actor["role"] not in ("teacher", "principal", "superadmin"):
        return jsonify({"success": False, "error": "Confidential incident reports are restricted to authorized faculty and leadership."}), 403

    enriched = _enrich_teacher_profile(actor) if actor["role"] == "teacher" else actor
    assigned_principal = _resolve_assigned_principal(enriched)
    escalation_recipient = _resolve_escalation_recipient()

    conn = _conn()
    try:
        suggestions = _involvement_suggestions(conn, enriched) if actor["role"] == "teacher" else []
        notif_rows = conn.execute(
            """
            SELECT id, incident_id, title, message, is_read, created_at
            FROM incident_notifications
            WHERE (recipient_id=? OR (recipient_email != '' AND lower(recipient_email)=?))
              AND recipient_role=?
            ORDER BY created_at DESC LIMIT 20
            """,
            (actor["id"], actor.get("email", "").lower(), actor["role"]),
        ).fetchall()
        notifications = [dict(r) for r in notif_rows]
    finally:
        conn.close()

    return jsonify({
        "success": True,
        "data": {
            "actor": enriched,
            "assigned_principal": assigned_principal,
            "escalation_recipient": escalation_recipient,
            "urgent_safety_contact": _urgent_safety_contact(),
            "categories": CATEGORIES,
            "priorities": [{"key": p, "label": PRIORITY_LABELS[p]} for p in PRIORITIES],
            "statuses": [{"key": s, "label": STATUS_LABELS[s]} for s in STATUSES],
            "involvement_suggestions": suggestions,
            "notifications": notifications,
        },
    })


@incident_bp.route("/api/incidents", methods=["GET"])
def list_incidents():
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    if actor["role"] not in ("teacher", "principal", "superadmin"):
        return jsonify({"success": False, "error": "Confidential incident reports are restricted to authorized faculty and leadership."}), 403

    q = (request.args.get("q") or "").strip().lower()
    category = (request.args.get("category") or "").strip().lower()
    priority = (request.args.get("priority") or "").strip().lower()
    status = (request.args.get("status") or "").strip().lower()

    conn = _conn()
    try:
        rows = conn.execute(
            "SELECT * FROM incident_reports WHERE status != 'withdrawn' ORDER BY submitted_at DESC, rowid DESC"
        ).fetchall()

        results = []
        for row in rows:
            if not _can_access_report(actor, row):
                continue
            if category and category != "all" and row["category"].lower() != category:
                continue
            if priority and priority != "all" and row["priority"].lower() != priority:
                continue
            if status and status != "all" and row["status"].lower() != status:
                continue
            if q:
                hay = " ".join([
                    row["reference_code"] or "",
                    row["title"] or "",
                    row["involved_subject"] or "",
                    row["description"] or "",
                    row["teacher_name"] or "",
                    row["department"] or "",
                    CATEGORY_MAP.get(row["category"], {}).get("label", ""),
                ]).lower()
                if q not in hay:
                    continue
            results.append(_serialize_report(conn, row, include_details=True))

        return jsonify({
            "success": True,
            "data": results,
            "meta": {"total": len(results)},
        })
    finally:
        conn.close()


@incident_bp.route("/api/incidents/<incident_id>", methods=["GET"])
def get_incident(incident_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    if actor["role"] not in ("teacher", "principal", "superadmin"):
        return jsonify({"success": False, "error": "Access denied."}), 403

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
        if not row or row["status"] == "withdrawn":
            return jsonify({"success": False, "error": "Incident report not found."}), 404
        if not _can_access_report(actor, row):
            return jsonify({"success": False, "error": "You are not authorized to view this confidential report."}), 403
        return jsonify({"success": True, "data": _serialize_report(conn, row, include_details=True)})
    finally:
        conn.close()


@incident_bp.route("/api/incidents", methods=["POST"])
def create_incident():
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    if actor["role"] != "teacher":
        return jsonify({"success": False, "error": "Only teachers may submit teacher incident reports."}), 403

    teacher = _enrich_teacher_profile(actor)

    if request.content_type and "multipart/form-data" in request.content_type.lower():
        form = request.form
        files = request.files.getlist("attachments")
    else:
        form = request.get_json(silent=True) or {}
        files = []

    title = str(form.get("title") or "").strip()
    category = str(form.get("category") or "").strip().lower()
    incident_at = str(form.get("incident_at") or "").strip()
    priority = str(form.get("priority") or "normal").strip().lower()
    involved_subject = str(form.get("involved_subject") or "").strip()
    description = str(form.get("description") or "").strip()
    routing_target = str(form.get("routing_target") or "principal").strip().lower()
    submission_token = str(form.get("submission_token") or "").strip()[:80]

    if len(title) < 3 or len(title) > 160:
        return jsonify({"success": False, "error": "Please enter a report title between 3 and 160 characters."}), 400
    if category not in CATEGORY_MAP:
        return jsonify({"success": False, "error": "Please select a valid incident category."}), 400
    if not incident_at or not re.match(r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?)?", incident_at):
        return jsonify({"success": False, "error": "Please provide a valid incident date and time."}), 400
    if priority not in PRIORITIES:
        return jsonify({"success": False, "error": "Please select a valid priority level."}), 400
    if len(involved_subject) > 160:
        return jsonify({"success": False, "error": "Student or class involved must be 160 characters or fewer."}), 400
    if len(description) < 10 or len(description) > 5000:
        return jsonify({"success": False, "error": "Please describe what happened (at least 10 characters)."}), 400
    if routing_target not in ("principal", "superadmin"):
        routing_target = "principal"

    # Validate files before touching DB
    valid_files: list[tuple[str, str, str, bytes]] = []
    if len(files) > MAX_ATTACHMENTS_PER_REPORT:
        return jsonify({"success": False, "error": f"A maximum of {MAX_ATTACHMENTS_PER_REPORT} attachments is allowed per report."}), 400
    for f in files:
        if not f or not f.filename:
            continue
        orig_name = os.path.basename(f.filename.replace("\\", "/")).strip()
        ext = orig_name.rsplit(".", 1)[-1].lower() if "." in orig_name else ""
        if ext not in ALLOWED_EXTS:
            return jsonify({"success": False, "error": f"Unsupported file format '.{ext}'. Allowed: PDF, PNG, JPG, WEBP, DOCX, TXT."}), 400
        raw = f.read()
        err_msg = _validate_attachment_bytes(ext, raw)
        if err_msg:
            return jsonify({"success": False, "error": f"{orig_name}: {err_msg}"}), 400
        valid_files.append((orig_name, ext, MIME_BY_EXT.get(ext, "application/octet-stream"), raw))

    if routing_target == "superadmin":
        recipient = _resolve_escalation_recipient()
        assigned_id = recipient["id"]
        assigned_name = f"{recipient['name']} (School Administration Oversight)"
        assigned_email = recipient["email"]
        notif_role = "superadmin"
    else:
        principal = _resolve_assigned_principal(teacher)
        assigned_id = principal["id"]
        assigned_name = principal["name"]
        assigned_email = principal["email"]
        notif_role = "principal"

    with _LOCK:
        conn = _conn()
        try:
            # Duplicate submission guard (idempotency token or rapid identical submit)
            if submission_token:
                dup = conn.execute(
                    "SELECT id, reference_code FROM incident_reports WHERE teacher_id=? AND submission_token=? AND status != 'withdrawn'",
                    (teacher["id"], submission_token),
                ).fetchone()
                if dup:
                    return jsonify({
                        "success": False,
                        "code": "DUPLICATE_SUBMISSION",
                        "error": f"This report ({dup['reference_code']}) has already been submitted.",
                    }), 409

            recent_cutoff = (_now_utc() - timedelta(seconds=30)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            dup_content = conn.execute(
                """
                SELECT id, reference_code FROM incident_reports
                WHERE teacher_id=? AND title=? AND incident_at=? AND description=?
                  AND status != 'withdrawn' AND submitted_at >= ?
                """,
                (teacher["id"], title, incident_at, description, recent_cutoff),
            ).fetchone()
            if dup_content:
                return jsonify({
                    "success": False,
                    "code": "DUPLICATE_SUBMISSION",
                    "error": f"An identical report ({dup_content['reference_code']}) was just submitted.",
                }), 409

            inc_id = f"inc-{uuid.uuid4().hex[:12]}"
            ref_code = _next_reference_code(conn)
            now_iso = _now_iso()

            conn.execute("BEGIN")
            conn.execute(
                """
                INSERT INTO incident_reports (
                  id, reference_code, title, category, priority, incident_at, involved_subject,
                  description, teacher_id, teacher_name, teacher_email, campus, department,
                  assigned_principal_id, assigned_principal_name, assigned_principal_email,
                  routing_target, status, submitted_at, acknowledged_at, under_review_at,
                  resolved_at, withdrawn_at, updated_at, submission_token
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'submitted', ?, '', '', '', '', ?, ?)
                """,
                (
                    inc_id, ref_code, title, category, priority, incident_at, involved_subject,
                    description, teacher["id"], teacher["name"], teacher.get("email", ""),
                    teacher.get("campus", ""), teacher.get("department", ""),
                    assigned_id, assigned_name, assigned_email,
                    routing_target, now_iso, now_iso, submission_token,
                ),
            )

            # Save private attachments
            if valid_files:
                report_dir = STORAGE_ROOT / inc_id
                report_dir.mkdir(parents=True, exist_ok=True)
                for orig_name, ext, mime_type, raw in valid_files:
                    att_id = f"att-{uuid.uuid4().hex[:10]}"
                    clean_name = re.sub(r"[^a-zA-Z0-9_.\-]", "_", orig_name)
                    stored_name = f"{att_id}_{clean_name}"
                    (report_dir / stored_name).write_bytes(raw)
                    conn.execute(
                        """
                        INSERT INTO incident_attachments
                          (id, incident_id, stored_name, original_name, mime_type, size_bytes, uploaded_by, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (att_id, inc_id, stored_name, orig_name, mime_type, len(raw), teacher["id"], now_iso),
                    )

            target_desc = (
                "School Administration Oversight (Escalated)"
                if routing_target == "superadmin"
                else assigned_name
            )
            _record_event(
                conn,
                inc_id,
                "submitted",
                teacher,
                f"Confidential incident report submitted to {target_desc}.",
                now_iso,
            )

            # Server-side 5s + 2s grace Undo window
            conn.execute(
                """
                INSERT INTO incident_undo_ops (incident_id, teacher_id, expires_at, created_at, consumed)
                VALUES (?, ?, ?, ?, 0)
                """,
                (inc_id, teacher["id"], time.time() + UNDO_WINDOW_SECONDS + UNDO_GRACE_SECONDS, now_iso),
            )

            # Notify assigned Principal (or Oversight)
            _create_notification(
                conn,
                inc_id,
                assigned_id,
                assigned_email,
                notif_role,
                f"New Confidential Incident Report: {ref_code}",
                f"{teacher['name']} ({teacher.get('department', 'Faculty')}) reported \"{title}\" ({PRIORITY_LABELS[priority]} priority).",
            )

            conn.execute("COMMIT")

            ACADEMIC.audit(
                teacher["id"],
                "teacher",
                "INCIDENT_SUBMITTED",
                "incident_report",
                inc_id,
                reason=f"{ref_code} ({category}, {priority}) routed to {routing_target}",
                details={"reference_code": ref_code, "attachments": len(valid_files)},
            )

            created_row = conn.execute("SELECT * FROM incident_reports WHERE id=?", (inc_id,)).fetchone()
            return jsonify({
                "success": True,
                "data": _serialize_report(conn, created_row, include_details=True),
                "undo_expires_in": int(UNDO_WINDOW_SECONDS),
            }), 201
        except Exception as exc:
            try:
                conn.execute("ROLLBACK")
            except Exception:
                pass
            return jsonify({"success": False, "error": f"Unable to save incident report: {exc}"}), 500
        finally:
            conn.close()


@incident_bp.route("/api/incidents/<incident_id>/undo", methods=["POST"])
def undo_incident_submission(incident_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    if actor["role"] != "teacher":
        return jsonify({"success": False, "error": "Only the submitting teacher may withdraw a report."}), 403

    with _LOCK:
        conn = _conn()
        try:
            row = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
            if not row:
                return jsonify({"success": False, "error": "Incident report not found."}), 404
            if not _can_access_report(actor, row):
                return jsonify({"success": False, "error": "You are not authorized to withdraw this report."}), 403

            if row["status"] != "submitted" or row["acknowledged_at"] or row["under_review_at"] or row["resolved_at"]:
                return jsonify({
                    "success": False,
                    "code": "ALREADY_REVIEWED",
                    "error": "This report has already been acknowledged or reviewed by the Principal and can no longer be undone.",
                }), 409

            undo_row = conn.execute(
                "SELECT * FROM incident_undo_ops WHERE incident_id=?",
                (incident_id,),
            ).fetchone()
            if not undo_row or int(undo_row["consumed"] or 0) == 1:
                return jsonify({
                    "success": False,
                    "code": "UNDO_ALREADY_USED",
                    "error": "This submission can no longer be undone.",
                }), 409
            if time.time() > float(undo_row["expires_at"] or 0):
                return jsonify({
                    "success": False,
                    "code": "UNDO_EXPIRED",
                    "error": "The 5-second Undo window has expired. Your report remains with the Principal.",
                }), 409

            now_iso = _now_iso()
            restored_draft = {
                "title": row["title"],
                "category": row["category"],
                "incident_at": row["incident_at"],
                "priority": row["priority"],
                "involved_subject": row["involved_subject"],
                "description": row["description"],
                "routing_target": row["routing_target"],
            }

            conn.execute("BEGIN")
            conn.execute(
                "UPDATE incident_reports SET status='withdrawn', withdrawn_at=?, updated_at=? WHERE id=?",
                (now_iso, now_iso, incident_id),
            )
            conn.execute("UPDATE incident_undo_ops SET consumed=1 WHERE incident_id=?", (incident_id,))
            _remove_submission_notification(conn, incident_id)
            conn.execute("COMMIT")

            ACADEMIC.audit(
                actor["id"],
                "teacher",
                "INCIDENT_UNDONE",
                "incident_report",
                incident_id,
                reason=f"{row['reference_code']} withdrawn within Undo window",
            )

            return jsonify({
                "success": True,
                "message": "Report withdrawn. Your draft has been restored for editing.",
                "data": {"id": incident_id, "restored_draft": restored_draft},
            })
        finally:
            conn.close()


def _require_principal_reviewer(conn: sqlite3.Connection, incident_id: str, actor: dict[str, Any]):
    if actor["role"] not in ("principal", "superadmin"):
        return None, (jsonify({"success": False, "error": "Only the assigned Principal or authorized Oversight may perform this action."}), 403)
    row = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
    if not row or row["status"] == "withdrawn":
        return None, (jsonify({"success": False, "error": "Incident report not found."}), 404)
    if not _can_access_report(actor, row):
        return None, (jsonify({"success": False, "error": "You are not authorized to access this confidential incident report."}), 403)
    return row, None


@incident_bp.route("/api/incidents/<incident_id>/acknowledge", methods=["POST"])
def acknowledge_incident(incident_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401

    payload = request.get_json(silent=True) or {}
    note = str(payload.get("note") or "").strip()[:1000]

    with _LOCK:
        conn = _conn()
        try:
            row, err = _require_principal_reviewer(conn, incident_id, actor)
            if err:
                return err
            if row["status"] == "resolved":
                return jsonify({"success": False, "error": "Resolved reports cannot be moved back to Acknowledged."}), 409
            if row["acknowledged_at"] and row["status"] in ("acknowledged", "under_review"):
                return jsonify({"success": True, "data": _serialize_report(conn, row)})

            now_iso = _now_iso()
            next_status = "acknowledged" if row["status"] == "submitted" else row["status"]
            conn.execute("BEGIN")
            conn.execute(
                "UPDATE incident_reports SET status=?, acknowledged_at=?, updated_at=? WHERE id=?",
                (next_status, row["acknowledged_at"] or now_iso, now_iso, incident_id),
            )
            _record_event(
                conn,
                incident_id,
                "acknowledged",
                actor,
                note or f"Report acknowledged by {actor['name']}.",
                now_iso,
            )
            _create_notification(
                conn,
                incident_id,
                row["teacher_id"],
                row["teacher_email"],
                "teacher",
                f"Incident Report Acknowledged: {row['reference_code']}",
                f"{actor['name']} acknowledged receipt of \"{row['title']}\".",
            )
            conn.execute("COMMIT")

            ACADEMIC.audit(actor["id"], actor["role"], "INCIDENT_ACKNOWLEDGED", "incident_report", incident_id, reason=row["reference_code"])
            updated = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
            return jsonify({"success": True, "data": _serialize_report(conn, updated)})
        finally:
            conn.close()


@incident_bp.route("/api/incidents/<incident_id>/review", methods=["POST"])
def start_review_incident(incident_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401

    payload = request.get_json(silent=True) or {}
    note = str(payload.get("note") or "").strip()[:1000]

    with _LOCK:
        conn = _conn()
        try:
            row, err = _require_principal_reviewer(conn, incident_id, actor)
            if err:
                return err
            if row["status"] == "resolved":
                return jsonify({"success": False, "error": "This incident report has already been resolved."}), 409
            if row["status"] == "under_review":
                return jsonify({"success": True, "data": _serialize_report(conn, row)})

            now_iso = _now_iso()
            conn.execute("BEGIN")
            if not row["acknowledged_at"]:
                _record_event(
                    conn,
                    incident_id,
                    "acknowledged",
                    actor,
                    f"Report acknowledged by {actor['name']}.",
                    now_iso,
                )
            conn.execute(
                """
                UPDATE incident_reports
                SET status='under_review',
                    acknowledged_at=CASE WHEN acknowledged_at='' THEN ? ELSE acknowledged_at END,
                    under_review_at=?,
                    updated_at=?
                WHERE id=?
                """,
                (now_iso, now_iso, now_iso, incident_id),
            )
            _record_event(
                conn,
                incident_id,
                "review_started",
                actor,
                note or f"Review started by {actor['name']}.",
                now_iso,
            )
            _create_notification(
                conn,
                incident_id,
                row["teacher_id"],
                row["teacher_email"],
                "teacher",
                f"Incident Review Started: {row['reference_code']}",
                f"{actor['name']} began reviewing \"{row['title']}\".",
            )
            conn.execute("COMMIT")

            ACADEMIC.audit(actor["id"], actor["role"], "INCIDENT_REVIEW_STARTED", "incident_report", incident_id, reason=row["reference_code"])
            updated = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
            return jsonify({"success": True, "data": _serialize_report(conn, updated)})
        finally:
            conn.close()


@incident_bp.route("/api/incidents/<incident_id>/respond", methods=["POST"])
def respond_to_incident(incident_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401

    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message") or "").strip()
    if len(message) < 2 or len(message) > 3000:
        return jsonify({"success": False, "error": "Please enter a response between 2 and 3,000 characters."}), 400

    with _LOCK:
        conn = _conn()
        try:
            row, err = _require_principal_reviewer(conn, incident_id, actor)
            if err:
                return err

            now_iso = _now_iso()
            conn.execute("BEGIN")
            # Responding from Submitted moves report to Acknowledged (locking Undo)
            if row["status"] == "submitted":
                _record_event(conn, incident_id, "acknowledged", actor, f"Report acknowledged by {actor['name']}.", now_iso)
                conn.execute(
                    "UPDATE incident_reports SET status='acknowledged', acknowledged_at=?, updated_at=? WHERE id=?",
                    (now_iso, now_iso, incident_id),
                )
            else:
                conn.execute("UPDATE incident_reports SET updated_at=? WHERE id=?", (now_iso, incident_id))

            _record_event(conn, incident_id, "response_added", actor, message, now_iso)
            _create_notification(
                conn,
                incident_id,
                row["teacher_id"],
                row["teacher_email"],
                "teacher",
                f"Principal Response Added: {row['reference_code']}",
                f"{actor['name']} added a private response to \"{row['title']}\".",
            )
            conn.execute("COMMIT")

            ACADEMIC.audit(actor["id"], actor["role"], "INCIDENT_RESPONSE_ADDED", "incident_report", incident_id, reason=row["reference_code"])
            updated = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
            return jsonify({"success": True, "data": _serialize_report(conn, updated)})
        finally:
            conn.close()


@incident_bp.route("/api/incidents/<incident_id>/resolve", methods=["POST"])
def resolve_incident(incident_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401

    payload = request.get_json(silent=True) or {}
    note = str(payload.get("note") or payload.get("message") or "").strip()[:3000]

    with _LOCK:
        conn = _conn()
        try:
            row, err = _require_principal_reviewer(conn, incident_id, actor)
            if err:
                return err
            if row["status"] == "resolved":
                return jsonify({"success": True, "data": _serialize_report(conn, row)})

            now_iso = _now_iso()
            conn.execute("BEGIN")
            if not row["acknowledged_at"]:
                _record_event(conn, incident_id, "acknowledged", actor, f"Report acknowledged by {actor['name']}.", now_iso)
            conn.execute(
                """
                UPDATE incident_reports
                SET status='resolved',
                    acknowledged_at=CASE WHEN acknowledged_at='' THEN ? ELSE acknowledged_at END,
                    resolved_at=?,
                    updated_at=?
                WHERE id=?
                """,
                (now_iso, now_iso, now_iso, incident_id),
            )
            _record_event(
                conn,
                incident_id,
                "resolved",
                actor,
                note or f"Incident marked as resolved by {actor['name']}.",
                now_iso,
            )
            _create_notification(
                conn,
                incident_id,
                row["teacher_id"],
                row["teacher_email"],
                "teacher",
                f"Incident Report Resolved: {row['reference_code']}",
                f"{actor['name']} marked \"{row['title']}\" as resolved.",
            )
            conn.execute("COMMIT")

            ACADEMIC.audit(actor["id"], actor["role"], "INCIDENT_RESOLVED", "incident_report", incident_id, reason=row["reference_code"])
            updated = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
            return jsonify({"success": True, "data": _serialize_report(conn, updated)})
        finally:
            conn.close()


@incident_bp.route("/api/incidents/<incident_id>/attachments/<att_id>", methods=["GET"])
def get_incident_attachment(incident_id: str, att_id: str):
    init_incident_schema()
    actor = _resolve_actor(request)
    if not actor:
        return jsonify({"success": False, "error": "Authentication required."}), 401
    if actor["role"] not in ("teacher", "principal", "superadmin"):
        return jsonify({"success": False, "error": "Confidential attachment access denied."}), 403

    conn = _conn()
    try:
        row = conn.execute("SELECT * FROM incident_reports WHERE id=?", (incident_id,)).fetchone()
        if not row or row["status"] == "withdrawn":
            return jsonify({"success": False, "error": "Incident report not found."}), 404
        if not _can_access_report(actor, row):
            return jsonify({"success": False, "error": "You are not authorized to access attachments for this report."}), 403

        att = conn.execute(
            "SELECT * FROM incident_attachments WHERE id=? AND incident_id=?",
            (att_id, incident_id),
        ).fetchone()
        if not att:
            return jsonify({"success": False, "error": "Attachment not found."}), 404

        safe_stored = os.path.basename(att["stored_name"])
        fpath = (STORAGE_ROOT / incident_id / safe_stored).resolve()
        expected_root = (STORAGE_ROOT / incident_id).resolve()
        if expected_root not in fpath.parents or not fpath.is_file():
            return jsonify({"success": False, "error": "Attachment file is missing from private storage."}), 404

        as_download = request.args.get("download") in ("1", "true", "yes")
        return send_file(
            fpath,
            mimetype=att["mime_type"] or "application/octet-stream",
            as_attachment=as_download,
            download_name=att["original_name"],
        )
    finally:
        conn.close()
