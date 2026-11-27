"""
NGIS-SYSTEM — Student Notebook & Academic Drive Backend API
=====================================================================
Provides a private, per-student academic drive, subject notebooks,
native rich-text documents, file storage, revision history, trash &
recovery, intelligent search, and multilingual PDF/DOCX/TXT export.

Security & Privacy:
- Strictly enforces authenticated student role and owner_id isolation.
- Binary files live in private `.data/notebook_storage/` (never public static).
- Rich-text HTML is sanitized via a strict tag/attribute/CSS allowlist.
- Optimistic revision concurrency prevents silent overwrites across devices.
"""
from __future__ import annotations

import base64
import html
import io
import json
import mimetypes
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import threading
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from flask import Blueprint, jsonify, request, send_file, session

notebook_bp = Blueprint("notebook_bp", __name__)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / ".data"
DB_PATH = Path(os.environ.get("NGIS_ACADEMIC_DB", str(DATA_DIR / "academic.sqlite3")))
STORAGE_ROOT = Path(os.environ.get("NGIS_NOTEBOOK_STORAGE", str(DATA_DIR / "notebook_storage")))
SYS_CFG_FILE = ROOT / "data" / "system_configuration.json"

_LOCK = threading.RLock()

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "webp", "txt", "docx", "pptx", "xlsx"}
MIME_BY_EXT = {
    "ngdoc": "application/vnd.ngis-doc",
    "pdf": "application/pdf",
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "txt": "text/plain; charset=utf-8",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}

DEFAULT_QUOTA_BYTES = 250 * 1024 * 1024        # 250 MB per student
DEFAULT_MAX_UPLOAD_BYTES = 25 * 1024 * 1024    # 25 MB per file
MAX_REVISIONS_PER_DOC = 25

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS notebook_folders (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  parent_id TEXT REFERENCES notebook_folders(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  kind TEXT NOT NULL DEFAULT 'folder',
  subject_key TEXT NOT NULL DEFAULT '',
  department TEXT NOT NULL DEFAULT '',
  icon_key TEXT NOT NULL DEFAULT 'folder',
  color_token TEXT NOT NULL DEFAULT 'forest',
  is_starred INTEGER NOT NULL DEFAULT 0,
  is_trashed INTEGER NOT NULL DEFAULT 0,
  trashed_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_nb_folders_owner ON notebook_folders(owner_id, is_trashed, parent_id);
CREATE INDEX IF NOT EXISTS idx_nb_folders_subj ON notebook_folders(owner_id, kind, subject_key);

CREATE TABLE IF NOT EXISTS notebook_items (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  folder_id TEXT REFERENCES notebook_folders(id) ON DELETE SET NULL,
  item_type TEXT NOT NULL DEFAULT 'document',
  title TEXT NOT NULL,
  mime_type TEXT NOT NULL DEFAULT 'application/vnd.ngis-doc',
  file_ext TEXT NOT NULL DEFAULT 'ngdoc',
  size_bytes INTEGER NOT NULL DEFAULT 0,
  storage_key TEXT NOT NULL DEFAULT '',
  content_html TEXT NOT NULL DEFAULT '',
  content_text TEXT NOT NULL DEFAULT '',
  page_mode TEXT NOT NULL DEFAULT 'page',
  subject_key TEXT NOT NULL DEFAULT '',
  department TEXT NOT NULL DEFAULT '',
  revision INTEGER NOT NULL DEFAULT 1,
  is_starred INTEGER NOT NULL DEFAULT 0,
  is_trashed INTEGER NOT NULL DEFAULT 0,
  trashed_at TEXT,
  last_opened_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_nb_items_owner ON notebook_items(owner_id, is_trashed, folder_id);
CREATE INDEX IF NOT EXISTS idx_nb_items_updated ON notebook_items(owner_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_nb_items_starred ON notebook_items(owner_id, is_starred, is_trashed);

CREATE TABLE IF NOT EXISTS notebook_revisions (
  id TEXT PRIMARY KEY,
  item_id TEXT NOT NULL REFERENCES notebook_items(id) ON DELETE CASCADE,
  owner_id TEXT NOT NULL,
  revision INTEGER NOT NULL,
  title TEXT NOT NULL,
  content_html TEXT NOT NULL,
  content_text TEXT NOT NULL,
  size_bytes INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_nb_rev_item ON notebook_revisions(item_id, revision DESC);

CREATE TABLE IF NOT EXISTS notebook_settings (
  owner_id TEXT PRIMARY KEY,
  view_mode TEXT NOT NULL DEFAULT 'grid',
  sort_by TEXT NOT NULL DEFAULT 'updated_at',
  sort_dir TEXT NOT NULL DEFAULT 'desc',
  notebooks_seeded INTEGER NOT NULL DEFAULT 0,
  updated_at TEXT NOT NULL
);
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _get_conn() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_notebook_schema() -> None:
    with _LOCK:
        conn = _get_conn()
        try:
            conn.executescript(SCHEMA_SQL)
            _migrate_notebook_schema(conn)
            conn.commit()
        finally:
            conn.close()


import json as _nb_json


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _migrate_notebook_schema(conn: sqlite3.Connection) -> None:
    _ensure_column(conn, "notebook_items", "tabs_json", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "notebook_items", "active_tab_id", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "notebook_revisions", "tabs_json", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "notebook_revisions", "active_tab_id", "TEXT NOT NULL DEFAULT ''")
    _ensure_column(conn, "notebook_settings", "per_page", "INTEGER NOT NULL DEFAULT 12")


def _sanitize_tabs_payload(
    raw_tabs: Any,
    fallback_html: str = "<p><br></p>",
    fallback_active_id: str = "",
) -> tuple[list[dict[str, str]], str, str, str, int]:
    """Normalize and sanitize document tabs while keeping active HTML and combined search text."""
    entries = raw_tabs if isinstance(raw_tabs, list) and len(raw_tabs) > 0 else [
        {"id": fallback_active_id or "tab-1", "title": "Tab 1", "content_html": fallback_html or "<p><br></p>"}
    ]
    sanitized: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for idx, entry in enumerate(entries[:30]):
        if not isinstance(entry, dict):
            continue
        raw_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(entry.get("id") or "").strip())[:40]
        if not raw_id or raw_id in seen_ids:
            raw_id = f"tab-{idx + 1}"
            while raw_id in seen_ids:
                raw_id = f"tab-{idx + 1}-{uuid.uuid4().hex[:4]}"
        seen_ids.add(raw_id)
        title = str(entry.get("title") or f"Tab {idx + 1}").strip()[:80] or f"Tab {idx + 1}"
        c_html, c_text = sanitize_notebook_html(str(entry.get("content_html") or "<p><br></p>"))
        sanitized.append({
            "id": raw_id,
            "title": title,
            "content_html": c_html,
            "content_text": c_text,
        })

    if not sanitized:
        c_html, c_text = sanitize_notebook_html(fallback_html or "<p><br></p>")
        sanitized = [{"id": "tab-1", "title": "Tab 1", "content_html": c_html, "content_text": c_text}]

    active_id = str(fallback_active_id or "").strip()
    active_tab = next((t for t in sanitized if t["id"] == active_id), sanitized[0])
    active_id = active_tab["id"]
    primary_html = active_tab["content_html"]
    combined_text = "\n\n".join(t["content_text"] for t in sanitized if t["content_text"]).strip()
    size_bytes = (
        len(_nb_json.dumps(sanitized, ensure_ascii=False).encode("utf-8"))
        if len(sanitized) > 1
        else len(primary_html.encode("utf-8"))
    )
    return sanitized, active_id, primary_html, combined_text, size_bytes


def _parse_item_tabs(row: sqlite3.Row, include_content: bool = False) -> tuple[list[dict[str, str]], str]:
    keys = row.keys() if hasattr(row, "keys") else ()
    raw_json = row["tabs_json"] if "tabs_json" in keys else ""
    saved_active = (row["active_tab_id"] if "active_tab_id" in keys else "") or ""
    parsed: list[dict[str, str]] = []
    if raw_json:
        try:
            loaded = _nb_json.loads(raw_json)
            if isinstance(loaded, list):
                for idx, entry in enumerate(loaded):
                    if not isinstance(entry, dict):
                        continue
                    tid = str(entry.get("id") or f"tab-{idx + 1}")
                    tname = str(entry.get("title") or f"Tab {idx + 1}")
                    th = str(entry.get("content_html") or "<p><br></p>")
                    tt = str(entry.get("content_text") or "")
                    tab_obj: dict[str, str] = {"id": tid, "title": tname}
                    if include_content:
                        tab_obj["content_html"] = th
                        tab_obj["content_text"] = tt
                    parsed.append(tab_obj)
        except Exception:
            parsed = []

    if not parsed:
        tab_obj = {"id": saved_active or "tab-1", "title": "Tab 1"}
        if include_content:
            tab_obj["content_html"] = row["content_html"] or "<p><br></p>"
            tab_obj["content_text"] = row["content_text"] or ""
        parsed = [tab_obj]

    active_id = saved_active if any(t["id"] == saved_active for t in parsed) else parsed[0]["id"]
    return parsed, active_id


def _enrich_item_tabs(data: dict[str, Any], row: sqlite3.Row, include_content: bool = False) -> dict[str, Any]:
    if data.get("item_type") == "document":
        tabs, active_id = _parse_item_tabs(row, include_content=include_content)
        data["tab_count"] = len(tabs)
        data["active_tab_id"] = active_id
        if include_content:
            data["tabs"] = tabs
            active_tab = next((t for t in tabs if t["id"] == active_id), tabs[0])
            data["content_html"] = active_tab.get("content_html", data.get("content_html", "<p><br></p>"))
            if not data.get("content_text"):
                data["content_text"] = active_tab.get("content_text", "")
    return data


def _compute_pagination(total_items: int, page: int, per_page: int) -> dict[str, Any]:
    safe_total = max(0, int(total_items))
    safe_per = max(1, min(48, int(per_page)))
    total_pages = max(1, (safe_total + safe_per - 1) // safe_per)
    safe_page = max(1, min(int(page), total_pages))
    return {
        "page": safe_page,
        "per_page": safe_per,
        "total_items": safe_total,
        "total_pages": total_pages,
        "has_prev": safe_page > 1,
        "has_next": safe_page < total_pages,
    }


def _get_limits() -> tuple[int, int]:
    """Read configurable storage quota & max upload limit."""
    quota = DEFAULT_QUOTA_BYTES
    max_upload = DEFAULT_MAX_UPLOAD_BYTES
    try:
        if os.environ.get("NGIS_NOTEBOOK_QUOTA_BYTES"):
            quota = max(1024 * 1024, int(os.environ["NGIS_NOTEBOOK_QUOTA_BYTES"]))
        elif SYS_CFG_FILE.exists():
            cfg = json.loads(SYS_CFG_FILE.read_text(encoding="utf-8"))
            if isinstance(cfg, dict) and cfg.get("notebookQuotaBytes"):
                quota = max(1024 * 1024, int(cfg["notebookQuotaBytes"]))
        if os.environ.get("NGIS_NOTEBOOK_MAX_UPLOAD_BYTES"):
            max_upload = max(1024 * 64, int(os.environ["NGIS_NOTEBOOK_MAX_UPLOAD_BYTES"]))
        elif SYS_CFG_FILE.exists():
            cfg = json.loads(SYS_CFG_FILE.read_text(encoding="utf-8"))
            if isinstance(cfg, dict) and cfg.get("notebookMaxUploadBytes"):
                max_upload = max(1024 * 64, int(cfg["notebookMaxUploadBytes"]))
    except Exception:
        pass
    return quota, max_upload


# ── Authentication & Student Ownership Gate ─────────────────────────────

def _resolve_authenticated_user() -> dict[str, Any] | None:
    """Resolve authenticated identity strictly from Bearer token or server session."""
    import server as srv

    user = srv._academic_user()
    if user:
        return dict(user)

    sess_user = session.get("user")
    if isinstance(sess_user, dict) and sess_user.get("role"):
        return dict(sess_user)

    token = (request.headers.get("X-Auth-Token") or request.cookies.get("ngis_token") or "").strip()
    if token:
        role_map = {
            "admin": "admin@ngis.edu.kh",
            "principal": "principal@ngis.edu.kh",
            "teacher": "teacher@ngis.edu.kh",
            "student": "student@ngis.edu.kh",
            "parent": "parent@ngis.edu.kh",
            "staff": "staff@ngis.edu.kh",
        }
        for role, email in role_map.items():
            if token == f"mock-jwt-token-{role}" and email in srv.AUTH_USERS:
                u = dict(srv.AUTH_USERS[email])
                if role == "student":
                    u["id"] = "2026-STD-0142"
                return u
        if token.startswith("um-session-"):
            try:
                from user_management_api import resolve_store_session
                u = resolve_store_session(token[len("um-session-"):])
                if u:
                    return dict(u)
            except Exception:
                pass
    return None


def _require_notebook_student():
    """Require an authenticated student user; non-students receive 403."""
    user = _resolve_authenticated_user()
    if not user:
        return None, (jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication is required to access Student Notebook."}}), 401)
    role = (user.get("role") or "").strip().lower()
    if role != "student":
        return None, (jsonify({"error": {"code": "FORBIDDEN", "message": "Student Notebook workspaces are strictly private to authenticated students."}}), 403)
    student_id = str(user.get("id") or "").strip()
    if not student_id:
        return None, (jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authenticated student identifier missing."}}), 401)
    return user, None


# ── Strict HTML Sanitizer & Plain Text Extractor ────────────────────────

_DROP_INNER_TAGS = {"script", "style", "iframe", "object", "embed", "applet", "noscript", "template", "form", "meta", "link", "base"}
_ALLOWED_TAGS = {
    "p", "div", "span", "br", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "strong", "b", "em", "i", "u", "s", "del", "ins", "sub", "sup",
    "blockquote", "pre", "code",
    "ul", "ol", "li",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td",
    "a", "img", "label", "input",
}
_VOID_TAGS = {"br", "hr", "img", "input"}
_SAFE_CSS_PROPS = {
    "text-align", "color", "background-color", "font-family",
    "font-size", "line-height", "margin-left", "padding-left",
    "width", "max-width", "list-style-type",
}
_DANGEROUS_CSS_RE = re.compile(r"(url\s*\(|expression\s*\(|@import|behavior\s*:|-moz-binding|javascript:|vbscript:)", re.I)
_SAFE_LINK_RE = re.compile(r"^(https?://|mailto:|#|/api/notebook/files/[a-zA-Z0-9_-]+/(?:content|download)$)", re.I)
_SAFE_IMG_RE = re.compile(r"^(/api/notebook/files/[a-zA-Z0-9_-]+/content|data:image/(?:png|jpeg|jpg|webp|gif);base64,[A-Za-z0-9+/=\s]+)$", re.I)


def _clean_style(raw_style: str) -> str:
    if not raw_style or _DANGEROUS_CSS_RE.search(raw_style):
        return ""
    kept = []
    for decl in raw_style.split(";"):
        if ":" not in decl:
            continue
        prop, val = decl.split(":", 1)
        prop_l = prop.strip().lower()
        val_s = val.strip()
        if prop_l in _SAFE_CSS_PROPS and val_s and not _DANGEROUS_CSS_RE.search(val_s):
            val_s = re.sub(r"[<>\"']", "", val_s)[:80]
            kept.append(f"{prop_l}: {val_s}")
    return "; ".join(kept)


class _SafeHTMLSanitizer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.out: list[str] = []
        self.text_parts: list[str] = []
        self.drop_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in _DROP_INNER_TAGS:
            self.drop_depth += 1
            return
        if self.drop_depth > 0 or t not in _ALLOWED_TAGS:
            return

        attr_map = {str(k).lower(): ("" if v is None else str(v)) for k, v in attrs if k}
        clean_attrs: list[tuple[str, str]] = []

        if t == "input":
            if attr_map.get("type", "").lower() != "checkbox":
                return
            clean_attrs.append(("type", "checkbox"))
            if "checked" in attr_map:
                clean_attrs.append(("checked", "checked"))
            clean_attrs.append(("class", "ngis-check-box"))
        else:
            if t == "a":
                href = attr_map.get("href", "").strip()
                if not _SAFE_LINK_RE.match(href):
                    href = "#"
                clean_attrs.append(("href", href))
                if href.startswith("http"):
                    clean_attrs.append(("target", "_blank"))
                    clean_attrs.append(("rel", "noopener noreferrer"))
                if "download" in attr_map:
                    clean_attrs.append(("download", re.sub(r"[^a-zA-Z0-9._ -]", "_", attr_map["download"])[:120]))
            elif t == "img":
                src = attr_map.get("src", "").strip()
                if not _SAFE_IMG_RE.match(src):
                    return
                clean_attrs.append(("src", src))
                if attr_map.get("alt"):
                    clean_attrs.append(("alt", attr_map["alt"][:160]))
                for dim in ("width", "height"):
                    if attr_map.get(dim) and re.match(r"^\d{1,4}(px|%)?$", attr_map[dim].strip()):
                        clean_attrs.append((dim, attr_map[dim].strip()))

            if "class" in attr_map:
                tokens = [c for c in re.split(r"\s+", attr_map["class"].strip()) if re.match(r"^(ngis-[a-z0-9_-]+|ql-[a-z0-9_-]+|checklist-item|is-checked)$", c)]
                if tokens:
                    clean_attrs.append(("class", " ".join(tokens[:8])))
            if "style" in attr_map:
                st = _clean_style(attr_map["style"])
                if st:
                    clean_attrs.append(("style", st))
            for data_k in ("data-tex", "data-page-break", "data-attachment-id", "data-file-name", "data-checked"):
                if data_k in attr_map:
                    clean_attrs.append((data_k, attr_map[data_k][:600]))
                    if data_k == "data-tex" and attr_map[data_k]:
                        self.text_parts.append(" " + attr_map[data_k] + " ")
            if t in ("td", "th"):
                for span_k in ("colspan", "rowspan"):
                    if attr_map.get(span_k, "").isdigit():
                        clean_attrs.append((span_k, str(max(1, min(20, int(attr_map[span_k]))))))
            if attr_map.get("contenteditable") == "false" and any(k == "class" and ("ngis-eq" in v or "ngis-page-break" in v or "ngis-attach-chip" in v) for k, v in clean_attrs):
                clean_attrs.append(("contenteditable", "false"))

        attr_str = "".join(f' {k}="{html.escape(v, quote=True)}"' for k, v in clean_attrs)
        self.out.append(f"<{t}{attr_str}>")
        if t in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "br", "blockquote", "pre"):
            self.text_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in _DROP_INNER_TAGS:
            if self.drop_depth > 0:
                self.drop_depth -= 1
            return
        if self.drop_depth > 0 or t not in _ALLOWED_TAGS or t in _VOID_TAGS:
            return
        self.out.append(f"</{t}>")

    def handle_data(self, data: str) -> None:
        if self.drop_depth > 0:
            return
        self.out.append(html.escape(data, quote=False))
        self.text_parts.append(data)

    def handle_entityref(self, name: str) -> None:
        if self.drop_depth > 0:
            return
        self.out.append(f"&{name};")
        self.text_parts.append(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        if self.drop_depth > 0:
            return
        self.out.append(f"&#{name};")
        self.text_parts.append(html.unescape(f"&#{name};"))


def sanitize_notebook_html(raw_html: str) -> tuple[str, str]:
    """Return (sanitized_html, plain_text)."""
    if not raw_html:
        return "<p><br></p>", ""
    parser = _SafeHTMLSanitizer()
    parser.feed(str(raw_html))
    parser.close()
    cleaned = "".join(parser.out).strip()
    if not cleaned:
        cleaned = "<p><br></p>"
    plain = re.sub(r"\n{3,}", "\n\n", "".join(parser.text_parts)).strip()
    return cleaned, plain


# ── Enrolled Subjects Discovery ─────────────────────────────────────────

_SUBJECT_ICON_RULES = [
    (("math", "calc", "alg", "geom", "stat"), "calculator", "Mathematics"),
    (("phys", "stem", "lab"), "physics", "Science & STEM"),
    (("chem", "bio", "science"), "microscope", "Science & STEM"),
    (("eng", "lit", "esl", "rhetoric"), "open-book", "English Language"),
    (("khmer", "moral", "civics", "history"), "books", "Khmer Studies"),
    (("chin", "mandarin", "hsk"), "book", "Chinese Language"),
    (("comp", "ict", "code", "cs"), "notepad", "Computer Science"),
    (("econ", "social", "human"), "classroom", "Social Studies"),
]


def _classify_subject(name: str, category: str = "") -> tuple[str, str]:
    blob = f"{name} {category}".lower()
    for keys, icon, dept in _SUBJECT_ICON_RULES:
        if any(k in blob for k in keys):
            return icon, dept
    return "notepad", (category.title() if category else "General Studies")


def _get_student_academic_context(student_id: str, user: dict[str, Any]) -> dict[str, Any]:
    """Retrieve authentic grade, class, departments, and enrolled subjects for student_id."""
    import server as srv

    student_rec = srv._student(student_id) or {}
    enrollments = student_rec.get("enrollments") or srv._student_enrollments_for(student_id) or []

    grade = student_rec.get("grade") or (enrollments[0].get("grade") if enrollments else "Grade 10")
    cls_name = student_rec.get("class") or (enrollments[0].get("class") if enrollments else "10A")
    campus = student_rec.get("campus") or (enrollments[0].get("campus") if enrollments else "Sen Sok")

    subjects_by_key: dict[str, dict[str, Any]] = {}

    # 1. Inspect SQLite academic store enrollments -> teacher_assignments -> subjects
    conn = _get_conn()
    try:
        rows = conn.execute(
            """
            SELECT DISTINCT s.id, s.code, s.name, s.category, e.class_id
            FROM enrollments e
            JOIN teacher_assignments ta ON ta.class_id = e.class_id AND ta.academic_year_id = e.academic_year_id
            JOIN subjects s ON s.id = ta.subject_id
            WHERE e.student_id = ? AND e.status = 'active'
            ORDER BY s.name ASC
            """,
            (student_id,),
        ).fetchall()
        for r in rows:
            s_name = r["name"]
            if "homeroom" in s_name.lower():
                continue
            icon_key, dept_label = _classify_subject(s_name, r["category"] or "")
            key = str(r["id"])
            subjects_by_key[key] = {
                "subject_key": key,
                "code": r["code"] or "",
                "name": s_name,
                "department": dept_label,
                "icon_key": icon_key,
                "class_id": r["class_id"],
            }
    except Exception:
        pass
    finally:
        conn.close()

    # 2. Augment from departmental enrollments in _student_enrollments_for()
    dept_default_subjects = {
        "english": ("subj-eng-lang", "ENG", "English Language & Literature", "English Language", "open-book"),
        "khmer": ("subj-khmer", "KHM", "Khmer Studies & Literature", "Khmer Studies", "books"),
        "chinese": ("subj-chinese", "CHN", "Chinese Language", "Chinese Language", "book"),
        "mathematics": ("subj-math", "MATH", "Mathematics", "Mathematics", "calculator"),
        "math": ("subj-math", "MATH", "Mathematics", "Mathematics", "calculator"),
        "science": ("subj-science", "SCI", "Science & Laboratory", "Science & STEM", "microscope"),
        "physics": ("subj-phys", "PHY", "Physics", "Science & STEM", "physics"),
        "chemistry": ("subj-chem", "CHEM", "Chemistry", "Science & STEM", "microscope"),
    }
    for en in enrollments:
        d_raw = (en.get("key") or en.get("department") or "").lower()
        for dk, (s_key, code, s_name, d_label, icon_key) in dept_default_subjects.items():
            if dk in d_raw:
                # Add if no subject already represents that department
                if not any(v["department"] == d_label for v in subjects_by_key.values()):
                    subjects_by_key[s_key] = {
                        "subject_key": s_key,
                        "code": code,
                        "name": s_name,
                        "department": d_label,
                        "icon_key": icon_key,
                        "class_id": en.get("class_id") or "",
                    }

    # Ensure core STEM & Humanities subjects exist if SQLite had sparse teacher_assignments
    if not subjects_by_key:
        for dk in ("math", "english", "khmer", "chinese", "science"):
            s_key, code, s_name, d_label, icon_key = dept_default_subjects[dk]
            subjects_by_key[s_key] = {
                "subject_key": s_key,
                "code": code,
                "name": s_name,
                "department": d_label,
                "icon_key": icon_key,
                "class_id": "",
            }

    full_name = student_rec.get("name") or f"{user.get('firstName', '')} {user.get('lastName', '')}".strip() or "Student"
    return {
        "student_id": student_id,
        "name": full_name,
        "grade": grade,
        "class": cls_name,
        "campus": campus,
        "enrollments": enrollments,
        "subjects": list(subjects_by_key.values()),
    }


def _ensure_student_notebooks(conn: sqlite3.Connection, student_id: str, ctx: dict[str, Any]) -> None:
    """Seed enrolled subject notebooks once per student without duplicating on later visits."""
    now = _now_iso()
    row = conn.execute("SELECT notebooks_seeded FROM notebook_settings WHERE owner_id = ?", (student_id,)).fetchone()
    if row and int(row["notebooks_seeded"] or 0) == 1:
        return

    if not row:
        conn.execute(
            """
            INSERT INTO notebook_settings (owner_id, view_mode, sort_by, sort_dir, notebooks_seeded, updated_at)
            VALUES (?, 'grid', 'updated_at', 'desc', 1, ?)
            """,
            (student_id, now),
        )
    else:
        conn.execute("UPDATE notebook_settings SET notebooks_seeded = 1, updated_at = ? WHERE owner_id = ?", (now, student_id))

    existing_keys = {
        r["subject_key"]
        for r in conn.execute(
            "SELECT subject_key FROM notebook_folders WHERE owner_id = ? AND kind IN ('subject_notebook', 'personal_notebook')",
            (student_id,),
        ).fetchall()
    }

    for subj in ctx["subjects"]:
        sk = subj["subject_key"]
        if sk in existing_keys:
            continue
        conn.execute(
            """
            INSERT INTO notebook_folders
              (id, owner_id, parent_id, name, kind, subject_key, department, icon_key, color_token, is_starred, is_trashed, created_at, updated_at)
            VALUES (?, ?, NULL, ?, 'subject_notebook', ?, ?, ?, 'forest', 0, 0, ?, ?)
            """,
            (f"nb-fld-{uuid.uuid4().hex[:12]}", student_id, subj["name"], sk, subj["department"], subj["icon_key"], now, now),
        )

    if "personal" not in existing_keys:
        conn.execute(
            """
            INSERT INTO notebook_folders
              (id, owner_id, parent_id, name, kind, subject_key, department, icon_key, color_token, is_starred, is_trashed, created_at, updated_at)
            VALUES (?, ?, NULL, 'Personal Notes', 'personal_notebook', 'personal', 'Personal Workspace', 'notepad', 'forest', 0, 0, ?, ?)
            """,
            (f"nb-fld-{uuid.uuid4().hex[:12]}", student_id, now, now),
        )
    conn.commit()


# ── Helpers: Usage, Breadcrumbs, Cycle Checks, Storage Paths ─────────────

def _storage_summary(conn: sqlite3.Connection, student_id: str) -> dict[str, Any]:
    quota, max_upload = _get_limits()
    row = conn.execute(
        "SELECT COALESCE(SUM(size_bytes), 0) AS used, COUNT(*) AS item_count FROM notebook_items WHERE owner_id = ?",
        (student_id,),
    ).fetchone()
    used = int(row["used"] or 0) if row else 0
    return {
        "used_bytes": used,
        "quota_bytes": quota,
        "max_upload_bytes": max_upload,
        "percent": round(min(100.0, (used / quota) * 100.0), 2) if quota > 0 else 0.0,
        "item_count": int(row["item_count"] or 0) if row else 0,
    }


def _folder_breadcrumbs(conn: sqlite3.Connection, owner_id: str, folder_id: str | None) -> list[dict[str, Any]]:
    crumbs: list[dict[str, Any]] = []
    seen = set()
    cur = folder_id
    while cur and cur not in seen:
        seen.add(cur)
        r = conn.execute(
            "SELECT id, parent_id, name, kind, subject_key, department, icon_key FROM notebook_folders WHERE id = ? AND owner_id = ?",
            (cur, owner_id),
        ).fetchone()
        if not r:
            break
        crumbs.append({
            "id": r["id"],
            "name": r["name"],
            "kind": r["kind"],
            "subject_key": r["subject_key"],
            "department": r["department"],
            "icon_key": r["icon_key"],
        })
        cur = r["parent_id"]
    crumbs.reverse()
    return crumbs


def _would_create_cycle(conn: sqlite3.Connection, owner_id: str, folder_id: str, target_parent_id: str | None) -> bool:
    if not target_parent_id:
        return False
    if folder_id == target_parent_id:
        return True
    cur = target_parent_id
    seen = set()
    while cur and cur not in seen:
        if cur == folder_id:
            return True
        seen.add(cur)
        row = conn.execute("SELECT parent_id FROM notebook_folders WHERE id = ? AND owner_id = ?", (cur, owner_id)).fetchone()
        cur = row["parent_id"] if row else None
    return False


def _owner_storage_dir(owner_id: str) -> Path:
    safe_owner = re.sub(r"[^a-zA-Z0-9_-]", "_", owner_id)
    d = (STORAGE_ROOT / safe_owner).resolve()
    root_res = STORAGE_ROOT.resolve()
    if root_res not in d.parents and d != root_res:
        raise ValueError("Invalid storage path")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _resolve_private_file(owner_id: str, storage_key: str) -> Path | None:
    if not storage_key or "/" in storage_key or "\\" in storage_key or ".." in storage_key:
        return None
    base = _owner_storage_dir(owner_id)
    target = (base / storage_key).resolve()
    if base not in target.parents:
        return None
    return target


def _safe_filename(name: str) -> str:
    base = os.path.basename(str(name or "").replace("\\", "/")).strip()
    base = re.sub(r"[\x00-\x1f<>:\"/\\|?*]+", "_", base)
    return base[:160] or "Untitled"


def _dedupe_title(conn: sqlite3.Connection, owner_id: str, folder_id: str | None, title: str, table: str = "notebook_items") -> str:
    if folder_id is None:
        parent_cond = "parent_id IS NULL" if table == "notebook_folders" else "folder_id IS NULL"
        rows = conn.execute(
            f"SELECT {'name' if table == 'notebook_folders' else 'title'} AS t FROM {table} WHERE owner_id = ? AND {parent_cond} AND is_trashed = 0",
            (owner_id,),
        ).fetchall()
    else:
        col_p = "parent_id" if table == "notebook_folders" else "folder_id"
        col_n = "name" if table == "notebook_folders" else "title"
        rows = conn.execute(
            f"SELECT {col_n} AS t FROM {table} WHERE owner_id = ? AND {col_p} = ? AND is_trashed = 0",
            (owner_id, folder_id),
        ).fetchall()
    existing = {str(r["t"]).lower() for r in rows}
    if title.lower() not in existing:
        return title
    stem, ext = os.path.splitext(title)
    idx = 2
    while True:
        candidate = f"{stem} ({idx}){ext}"
        if candidate.lower() not in existing:
            return candidate
        idx += 1


def _validate_upload_bytes(ext: str, data: bytes) -> str | None:
    if not data:
        return "Uploaded file is empty (0 bytes)."
    if ext == "pdf":
        if not data.lstrip().startswith(b"%PDF-"):
            return "Invalid PDF signature."
    elif ext == "png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return "Invalid PNG signature."
    elif ext in ("jpg", "jpeg"):
        if not data.startswith(b"\xff\xd8\xff"):
            return "Invalid JPEG signature."
    elif ext == "webp":
        if not (len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            return "Invalid WEBP signature."
    elif ext in ("docx", "pptx", "xlsx"):
        if not data.startswith(b"PK\x03\x04"):
            return f"Invalid .{ext} archive signature."
    elif ext == "txt":
        if data.startswith((b"MZ", b"\x7fELF")) or b"\x00" in data[:1024]:
            return "Invalid plain text file."
    else:
        return f"Unsupported file extension .{ext}."
    return None


def _serialize_folder(row: sqlite3.Row, doc_count: int = 0) -> dict[str, Any]:
    return {
        "id": row["id"],
        "parent_id": row["parent_id"],
        "name": row["name"],
        "kind": row["kind"],
        "subject_key": row["subject_key"],
        "department": row["department"],
        "icon_key": row["icon_key"],
        "color_token": row["color_token"],
        "is_starred": bool(row["is_starred"]),
        "is_trashed": bool(row["is_trashed"]),
        "trashed_at": row["trashed_at"],
        "doc_count": doc_count,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _serialize_item(row: sqlite3.Row, folder_names: dict[str, str] | None = None, include_content: bool = False) -> dict[str, Any]:
    fid = row["folder_id"]
    out = {
        "id": row["id"],
        "folder_id": fid,
        "folder_name": (folder_names or {}).get(fid, "My Drive") if fid else "My Drive",
        "item_type": row["item_type"],
        "title": row["title"],
        "mime_type": row["mime_type"],
        "file_ext": row["file_ext"],
        "size_bytes": int(row["size_bytes"] or 0),
        "page_mode": row["page_mode"],
        "subject_key": row["subject_key"],
        "department": row["department"],
        "revision": int(row["revision"] or 1),
        "is_starred": bool(row["is_starred"]),
        "is_trashed": bool(row["is_trashed"]),
        "trashed_at": row["trashed_at"],
        "last_opened_at": row["last_opened_at"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "excerpt": (row["content_text"] or "")[:180],
    }
    if include_content:
        out["content_html"] = row["content_html"]
        out["content_text"] = row["content_text"]
    return out


# ── API Endpoints: Bootstrap & Browse & Search ──────────────────────────

@notebook_bp.route("/api/notebook/bootstrap", methods=["GET"])
def api_notebook_bootstrap():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    ctx = _get_student_academic_context(student_id, user)

    with _LOCK:
        conn = _get_conn()
        try:
            _ensure_student_notebooks(conn, student_id, ctx)
            prefs = conn.execute(
                "SELECT view_mode, sort_by, sort_dir, per_page FROM notebook_settings WHERE owner_id = ?",
                (student_id,),
            ).fetchone()
            nb_rows = conn.execute(
                """
                SELECT f.*,
                  (SELECT COUNT(*) FROM notebook_items i WHERE i.owner_id = f.owner_id AND i.folder_id = f.id AND i.is_trashed = 0) AS doc_count,
                  (SELECT MAX(i.updated_at) FROM notebook_items i WHERE i.owner_id = f.owner_id AND i.folder_id = f.id AND i.is_trashed = 0) AS latest_item_at
                FROM notebook_folders f
                WHERE f.owner_id = ? AND f.is_trashed = 0 AND f.kind IN ('subject_notebook', 'personal_notebook')
                ORDER BY CASE WHEN f.kind='subject_notebook' THEN 0 ELSE 1 END, f.name ASC
                """,
                (student_id,),
            ).fetchall()

            notebooks = []
            for r in nb_rows:
                d = _serialize_folder(r, int(r["doc_count"] or 0))
                if r["latest_item_at"] and r["latest_item_at"] > d["updated_at"]:
                    d["updated_at"] = r["latest_item_at"]
                notebooks.append(d)

            counts_row = conn.execute(
                """
                SELECT
                  SUM(CASE WHEN is_trashed = 0 THEN 1 ELSE 0 END) AS active_items,
                  SUM(CASE WHEN is_trashed = 0 AND is_starred = 1 THEN 1 ELSE 0 END) AS starred_items,
                  SUM(CASE WHEN is_trashed = 1 THEN 1 ELSE 0 END) AS trashed_items
                FROM notebook_items WHERE owner_id = ?
                """,
                (student_id,),
            ).fetchone()
            trash_fld_row = conn.execute(
                "SELECT COUNT(*) AS c FROM notebook_folders WHERE owner_id = ? AND is_trashed = 1",
                (student_id,),
            ).fetchone()

            storage = _storage_summary(conn, student_id)
            return jsonify({
                "success": True,
                "data": {
                    "student": ctx,
                    "notebooks": notebooks,
                    "storage": storage,
                    "preferences": {
                        "view_mode": prefs["view_mode"] if prefs else "grid",
                        "sort_by": prefs["sort_by"] if prefs else "updated_at",
                        "sort_dir": prefs["sort_dir"] if prefs else "desc",
                        "per_page": int(prefs["per_page"] or 12) if prefs else 12,
                    },
                    "counts": {
                        "active": int((counts_row["active_items"] or 0) if counts_row else 0),
                        "starred": int((counts_row["starred_items"] or 0) if counts_row else 0),
                        "trash": int((counts_row["trashed_items"] or 0) if counts_row else 0) + int((trash_fld_row["c"] or 0) if trash_fld_row else 0),
                        "notebooks": len(notebooks),
                    },
                },
            })
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/browse", methods=["GET"])
def api_notebook_browse():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    view = (request.args.get("view") or "home").strip().lower()
    folder_id = (request.args.get("folder_id") or "").strip() or None
    q = (request.args.get("q") or "").strip()
    filter_type = (request.args.get("type") or "").strip().lower()
    filter_subject = (request.args.get("subject") or "").strip()
    filter_dept = (request.args.get("department") or "").strip()
    filter_date = (request.args.get("date_range") or "").strip().lower()
    filter_starred = (request.args.get("starred") or "").strip().lower()
    sort_by = (request.args.get("sort") or "updated_at").strip().lower()
    sort_dir = "asc" if (request.args.get("dir") or "desc").strip().lower() == "asc" else "desc"
    req_page = request.args.get("page", default=1, type=int) or 1
    req_per_page = request.args.get("per_page", type=int)

    sort_col_map = {
        "name": "LOWER(title)",
        "title": "LOWER(title)",
        "type": "file_ext",
        "size": "size_bytes",
        "updated_at": "updated_at",
        "created_at": "created_at",
    }
    item_order = f"{sort_col_map.get(sort_by, 'updated_at')} {sort_dir.upper()}, updated_at DESC"
    fld_col_map = {
        "name": "LOWER(name)",
        "title": "LOWER(name)",
        "updated_at": "updated_at",
        "created_at": "created_at",
    }
    fld_order = f"{fld_col_map.get(sort_by, 'LOWER(name)')} {'ASC' if sort_by in ('name','title') and sort_dir=='asc' else ('DESC' if sort_by in ('updated_at','created_at') else 'ASC')}"

    with _LOCK:
        conn = _get_conn()
        try:
            ctx = _get_student_academic_context(student_id, user)
            _ensure_student_notebooks(conn, student_id, ctx)

            all_folders = conn.execute(
                "SELECT id, name, parent_id, kind FROM notebook_folders WHERE owner_id = ?",
                (student_id,),
            ).fetchall()
            folder_names = {r["id"]: r["name"] for r in all_folders}

            current_folder = None
            breadcrumbs = []
            if folder_id:
                cf = conn.execute(
                    "SELECT * FROM notebook_folders WHERE id = ? AND owner_id = ?",
                    (folder_id, student_id),
                ).fetchone()
                if not cf:
                    return jsonify({"error": {"code": "NOT_FOUND", "message": "Folder not found."}}), 404
                current_folder = _serialize_folder(cf)
                breadcrumbs = _folder_breadcrumbs(conn, student_id, folder_id)

            is_trash = 1 if view == "trash" else 0
            search_mode = bool(q or filter_type or filter_subject or filter_dept or filter_date or filter_starred == "1")

            # Query Folders
            fld_where = ["owner_id = ?", "is_trashed = ?"]
            fld_params: list[Any] = [student_id, is_trash]

            if view == "trash":
                pass
            elif search_mode:
                if q:
                    fld_where.append("(LOWER(name) LIKE ? OR LOWER(department) LIKE ?)")
                    like = f"%{q.lower()}%"
                    fld_params.extend([like, like])
                if filter_subject:
                    fld_where.append("subject_key = ?")
                    fld_params.append(filter_subject)
                if filter_dept:
                    fld_where.append("LOWER(department) = ?")
                    fld_params.append(filter_dept.lower())
                if filter_starred == "1":
                    fld_where.append("is_starred = 1")
                if folder_id:
                    fld_where.append("parent_id = ?")
                    fld_params.append(folder_id)
            elif folder_id:
                fld_where.append("parent_id = ?")
                fld_params.append(folder_id)
            elif view == "notebooks":
                fld_where.append("kind IN ('subject_notebook', 'personal_notebook')")
            elif view == "drive":
                fld_where.append("parent_id IS NULL")
            elif view == "home":
                fld_where.append("parent_id IS NULL AND kind = 'folder'")
            elif view == "starred":
                fld_where.append("is_starred = 1")
            elif view == "recent":
                fld_where.append("1 = 0")

            fld_rows = conn.execute(
                f"""
                SELECT f.*,
                  (SELECT COUNT(*) FROM notebook_items i WHERE i.owner_id = f.owner_id AND i.folder_id = f.id AND i.is_trashed = 0) AS doc_count
                FROM notebook_folders f
                WHERE {' AND '.join(fld_where)}
                ORDER BY {fld_order}
                """,
                fld_params,
            ).fetchall()
            folders = [_serialize_folder(r, int(r["doc_count"] or 0)) for r in fld_rows]

            # Query Items (Native Docs + Uploaded Files)
            itm_where = ["owner_id = ?", "is_trashed = ?"]
            itm_params: list[Any] = [student_id, is_trash]

            if view == "trash":
                pass
            elif search_mode:
                if q:
                    itm_where.append("(LOWER(title) LIKE ? OR LOWER(content_text) LIKE ? OR LOWER(department) LIKE ? OR LOWER(subject_key) LIKE ?)")
                    like = f"%{q.lower()}%"
                    itm_params.extend([like, like, like, like])
                if filter_type:
                    if filter_type == "document":
                        itm_where.append("item_type = 'document'")
                    elif filter_type == "image":
                        itm_where.append("file_ext IN ('png','jpg','jpeg','webp')")
                    elif filter_type == "office":
                        itm_where.append("file_ext IN ('docx','pptx','xlsx')")
                    else:
                        itm_where.append("file_ext = ?")
                        itm_params.append(filter_type)
                if filter_subject:
                    itm_where.append("subject_key = ?")
                    itm_params.append(filter_subject)
                if filter_dept:
                    itm_where.append("LOWER(department) = ?")
                    itm_params.append(filter_dept.lower())
                if filter_starred == "1":
                    itm_where.append("is_starred = 1")
                if folder_id:
                    itm_where.append("folder_id = ?")
                    itm_params.append(folder_id)
                if filter_date in ("today", "7d", "30d"):
                    days = 1 if filter_date == "today" else (7 if filter_date == "7d" else 30)
                    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
                    itm_where.append("updated_at >= ?")
                    itm_params.append(cutoff)
            elif folder_id:
                itm_where.append("folder_id = ?")
                itm_params.append(folder_id)
            elif view == "drive":
                # Drive root shows root-level items (or all items if navigating from root)
                itm_where.append("folder_id IS NULL")
            elif view == "starred":
                itm_where.append("is_starred = 1")
            elif view in ("home", "recent"):
                pass
            elif view == "notebooks":
                itm_where.append("1 = 0")

            # Pagination (items only; folders are always fully returned).
            # Home root uses compact mode (up to 24 recent items + Show More/Less in UI).
            # Collection views (Drive, Subject folders, Recent, Starred, Trash, Search) use server-side page/per_page.
            pref_row = conn.execute("SELECT per_page FROM notebook_settings WHERE owner_id = ?", (student_id,)).fetchone()
            saved_per = int(pref_row["per_page"] or 12) if pref_row else 12
            per_page = max(6, min(48, int(req_per_page if req_per_page is not None else saved_per)))

            total_row = conn.execute(
                f"SELECT COUNT(*) AS c FROM notebook_items WHERE {' AND '.join(itm_where)}",
                itm_params,
            ).fetchone()
            total_items = int(total_row["c"] or 0) if total_row else 0

            is_home_compact = (view == "home" and not search_mode and not folder_id and not request.args.get("page"))
            if is_home_compact:
                home_limit = 24
                itm_rows = conn.execute(
                    f"SELECT * FROM notebook_items WHERE {' AND '.join(itm_where)} ORDER BY {item_order} LIMIT ?",
                    [*itm_params, home_limit],
                ).fetchall()
                pagination_meta = _compute_pagination(total_items, 1, home_limit)
                pagination_meta["total"] = total_items
                pagination_meta["pages_total"] = pagination_meta["total_pages"]
                pagination_meta["mode"] = "compact"
            else:
                pagination_meta = _compute_pagination(total_items, req_page, per_page)
                pagination_meta["total"] = total_items
                pagination_meta["pages_total"] = pagination_meta["total_pages"]
                pagination_meta["mode"] = "paged"
                offset = (pagination_meta["page"] - 1) * pagination_meta["per_page"]
                itm_rows = conn.execute(
                    f"SELECT * FROM notebook_items WHERE {' AND '.join(itm_where)} ORDER BY {item_order} LIMIT ? OFFSET ?",
                    [*itm_params, pagination_meta["per_page"], offset],
                ).fetchall()
            items = [
                _enrich_item_tabs(_serialize_item(r, folder_names=folder_names, include_content=False), r, include_content=False)
                for r in itm_rows
            ]

            # Build full folder tree list for Move dialog (excluding trashed)
            tree_rows = conn.execute(
                "SELECT id, parent_id, name, kind, subject_key, department FROM notebook_folders WHERE owner_id = ? AND is_trashed = 0 ORDER BY name ASC",
                (student_id,),
            ).fetchall()
            folder_tree = [
                {
                    "id": r["id"],
                    "parent_id": r["parent_id"],
                    "name": r["name"],
                    "kind": r["kind"],
                    "subject_key": r["subject_key"],
                    "department": r["department"],
                }
                for r in tree_rows
            ]

            return jsonify({
                "success": True,
                "data": {
                    "view": view,
                    "current_folder": current_folder,
                    "breadcrumbs": breadcrumbs,
                    "folders": folders,
                    "items": items,
                    "pagination": pagination_meta,
                    "folder_tree": folder_tree,
                    "storage": _storage_summary(conn, student_id),
                },
            })
        finally:
            conn.close()


# ── API Endpoints: Preferences ──────────────────────────────────────────

@notebook_bp.route("/api/notebook/preferences", methods=["PATCH"])
def api_notebook_preferences():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    body = request.get_json(silent=True) or {}
    view_mode = body.get("view_mode")
    sort_by = body.get("sort_by")
    sort_dir = body.get("sort_dir")
    per_page = body.get("per_page")
    now = _now_iso()

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_settings WHERE owner_id = ?", (student_id,)).fetchone()
            cur_vm = row["view_mode"] if row else "grid"
            cur_sb = row["sort_by"] if row else "updated_at"
            cur_sd = row["sort_dir"] if row else "desc"
            cur_pp = int(row["per_page"] or 12) if row else 12
            if view_mode in ("grid", "list"):
                cur_vm = view_mode
            if sort_by in ("updated_at", "created_at", "name", "title", "type", "size"):
                cur_sb = sort_by
            if sort_dir in ("asc", "desc"):
                cur_sd = sort_dir
            if per_page is not None:
                try:
                    cur_pp = max(6, min(48, int(per_page)))
                except (TypeError, ValueError):
                    pass

            if row:
                conn.execute(
                    "UPDATE notebook_settings SET view_mode = ?, sort_by = ?, sort_dir = ?, per_page = ?, updated_at = ? WHERE owner_id = ?",
                    (cur_vm, cur_sb, cur_sd, cur_pp, now, student_id),
                )
            else:
                conn.execute(
                    "INSERT INTO notebook_settings (owner_id, view_mode, sort_by, sort_dir, per_page, notebooks_seeded, updated_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
                    (student_id, cur_vm, cur_sb, cur_sd, cur_pp, now),
                )
            conn.commit()
            return jsonify({"success": True, "data": {"view_mode": cur_vm, "sort_by": cur_sb, "sort_dir": cur_sd, "per_page": cur_pp}})
        finally:
            conn.close()


# ── API Endpoints: Folders & Notebooks ──────────────────────────────────

@notebook_bp.route("/api/notebook/folders", methods=["POST"])
def api_create_folder():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    body = request.get_json(silent=True) or {}

    name = str(body.get("name") or "").strip()[:120]
    if not name:
        return jsonify({"error": {"code": "VALIDATION_ERROR", "message": "Folder or notebook name is required."}}), 400
    kind = str(body.get("kind") or "folder").strip()
    if kind not in ("folder", "subject_notebook", "personal_notebook"):
        kind = "folder"
    parent_id = (body.get("parent_id") or "").strip() or None
    subject_key = str(body.get("subject_key") or "").strip()[:80]
    department = str(body.get("department") or "").strip()[:80]
    icon_key = str(body.get("icon_key") or ("notepad" if kind != "folder" else "folder")).strip()[:40]

    with _LOCK:
        conn = _get_conn()
        try:
            if parent_id:
                parent = conn.execute(
                    "SELECT id, subject_key, department FROM notebook_folders WHERE id = ? AND owner_id = ? AND is_trashed = 0",
                    (parent_id, student_id),
                ).fetchone()
                if not parent:
                    return jsonify({"error": {"code": "NOT_FOUND", "message": "Destination parent folder not found."}}), 404
                if not subject_key:
                    subject_key = parent["subject_key"]
                if not department:
                    department = parent["department"]

            unique_name = _dedupe_title(conn, student_id, parent_id, name, table="notebook_folders")
            fid = f"nb-fld-{uuid.uuid4().hex[:12]}"
            now = _now_iso()
            conn.execute(
                """
                INSERT INTO notebook_folders
                  (id, owner_id, parent_id, name, kind, subject_key, department, icon_key, color_token, is_starred, is_trashed, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'forest', 0, 0, ?, ?)
                """,
                (fid, student_id, parent_id, unique_name, kind, subject_key, department, icon_key, now, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM notebook_folders WHERE id = ?", (fid,)).fetchone()
            return jsonify({"success": True, "data": _serialize_folder(row, 0)}), 201
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/folders/<folder_id>", methods=["PATCH"])
def api_update_folder(folder_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    body = request.get_json(silent=True) or {}

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_folders WHERE id = ? AND owner_id = ?", (folder_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Folder not found."}}), 404

            name = row["name"]
            if "name" in body:
                cand = str(body.get("name") or "").strip()[:120]
                if not cand:
                    return jsonify({"error": {"code": "VALIDATION_ERROR", "message": "Folder name cannot be empty."}}), 400
                name = cand

            parent_id = row["parent_id"]
            if "parent_id" in body:
                new_parent = (body.get("parent_id") or "").strip() or None
                if new_parent:
                    target = conn.execute(
                        "SELECT id FROM notebook_folders WHERE id = ? AND owner_id = ? AND is_trashed = 0",
                        (new_parent, student_id),
                    ).fetchone()
                    if not target:
                        return jsonify({"error": {"code": "NOT_FOUND", "message": "Target parent folder not found."}}), 404
                    if _would_create_cycle(conn, student_id, folder_id, new_parent):
                        return jsonify({"error": {"code": "INVALID_MOVE", "message": "Cannot move a folder into itself or one of its subfolders."}}), 400
                parent_id = new_parent

            is_starred = int(row["is_starred"])
            if "is_starred" in body:
                is_starred = 1 if body["is_starred"] else 0

            now = _now_iso()
            conn.execute(
                "UPDATE notebook_folders SET name = ?, parent_id = ?, is_starred = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
                (name, parent_id, is_starred, now, folder_id, student_id),
            )
            conn.commit()
            updated = conn.execute("SELECT * FROM notebook_folders WHERE id = ?", (folder_id,)).fetchone()
            return jsonify({"success": True, "data": _serialize_folder(updated)})
        finally:
            conn.close()


def _collect_subtree_folder_ids(conn: sqlite3.Connection, owner_id: str, root_id: str) -> list[str]:
    ids = [root_id]
    queue = [root_id]
    while queue:
        cur = queue.pop(0)
        children = conn.execute("SELECT id FROM notebook_folders WHERE owner_id = ? AND parent_id = ?", (owner_id, cur)).fetchall()
        for c in children:
            cid = c["id"]
            if cid not in ids:
                ids.append(cid)
                queue.append(cid)
    return ids


@notebook_bp.route("/api/notebook/folders/<folder_id>", methods=["DELETE"])
def api_delete_folder(folder_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    permanent = request.args.get("permanent") in ("1", "true", "yes")

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_folders WHERE id = ? AND owner_id = ?", (folder_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Folder not found."}}), 404

            sub_ids = _collect_subtree_folder_ids(conn, student_id, folder_id)
            placeholders = ",".join(["?"] * len(sub_ids))

            if permanent:
                # Delete physical files for all items inside subtree
                files = conn.execute(
                    f"SELECT storage_key FROM notebook_items WHERE owner_id = ? AND folder_id IN ({placeholders}) AND storage_key != ''",
                    [student_id, *sub_ids],
                ).fetchall()
                for f in files:
                    p = _resolve_private_file(student_id, f["storage_key"])
                    if p and p.exists():
                        try:
                            p.unlink()
                        except OSError:
                            pass
                conn.execute(
                    f"DELETE FROM notebook_items WHERE owner_id = ? AND folder_id IN ({placeholders})",
                    [student_id, *sub_ids],
                )
                conn.execute(
                    f"DELETE FROM notebook_folders WHERE owner_id = ? AND id IN ({placeholders})",
                    [student_id, *sub_ids],
                )
                conn.commit()
                return jsonify({"success": True, "deleted": True, "storage": _storage_summary(conn, student_id)})

            now = _now_iso()
            conn.execute(
                f"UPDATE notebook_folders SET is_trashed = 1, trashed_at = ?, updated_at = ? WHERE owner_id = ? AND id IN ({placeholders})",
                [now, now, student_id, *sub_ids],
            )
            conn.execute(
                f"UPDATE notebook_items SET is_trashed = 1, trashed_at = ?, updated_at = ? WHERE owner_id = ? AND folder_id IN ({placeholders})",
                [now, now, student_id, *sub_ids],
            )
            conn.commit()
            return jsonify({"success": True, "trashed": True, "storage": _storage_summary(conn, student_id)})
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/folders/<folder_id>/restore", methods=["POST"])
def api_restore_folder(folder_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_folders WHERE id = ? AND owner_id = ?", (folder_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Folder not found."}}), 404

            # If parent folder is trashed or missing, restore into My Drive root so it's accessible
            new_parent = row["parent_id"]
            if new_parent:
                p = conn.execute("SELECT is_trashed FROM notebook_folders WHERE id = ? AND owner_id = ?", (new_parent, student_id)).fetchone()
                if not p or int(p["is_trashed"] or 0) == 1:
                    new_parent = None

            sub_ids = _collect_subtree_folder_ids(conn, student_id, folder_id)
            placeholders = ",".join(["?"] * len(sub_ids))
            now = _now_iso()
            conn.execute(
                f"UPDATE notebook_folders SET is_trashed = 0, trashed_at = NULL, updated_at = ? WHERE owner_id = ? AND id IN ({placeholders})",
                [now, student_id, *sub_ids],
            )
            conn.execute(
                "UPDATE notebook_folders SET parent_id = ? WHERE owner_id = ? AND id = ?",
                (new_parent, student_id, folder_id),
            )
            conn.execute(
                f"UPDATE notebook_items SET is_trashed = 0, trashed_at = NULL, updated_at = ? WHERE owner_id = ? AND folder_id IN ({placeholders})",
                [now, student_id, *sub_ids],
            )
            conn.commit()
            return jsonify({"success": True, "restored": True})
        finally:
            conn.close()


# ── API Endpoints: Native Documents & File Items ────────────────────────

@notebook_bp.route("/api/notebook/items", methods=["POST"])
def api_create_document():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    body = request.get_json(silent=True) or {}

    title = str(body.get("title") or "Untitled Document").strip()[:160] or "Untitled Document"
    folder_id = (body.get("folder_id") or "").strip() or None
    subject_key = str(body.get("subject_key") or "").strip()[:80]
    department = str(body.get("department") or "").strip()[:80]
    page_mode = "continuous" if body.get("page_mode") == "continuous" else "page"
    raw_html = body.get("content_html") or "<p><br></p>"
    sanitized_tabs, active_tab_id, clean_html, plain_text, size_bytes = _sanitize_tabs_payload(
        body.get("tabs"),
        fallback_html=raw_html,
        fallback_active_id=str(body.get("active_tab_id") or ""),
    )
    tabs_json = _nb_json.dumps(sanitized_tabs, ensure_ascii=False)

    with _LOCK:
        conn = _get_conn()
        try:
            quota, _ = _get_limits()
            storage = _storage_summary(conn, student_id)
            if storage["used_bytes"] + size_bytes > quota:
                return jsonify({"error": {"code": "QUOTA_EXCEEDED", "message": "Storage quota exceeded. Please free up space in Trash before creating new documents."}}), 413

            if folder_id:
                fld = conn.execute(
                    "SELECT id, subject_key, department FROM notebook_folders WHERE id = ? AND owner_id = ? AND is_trashed = 0",
                    (folder_id, student_id),
                ).fetchone()
                if not fld:
                    return jsonify({"error": {"code": "NOT_FOUND", "message": "Target folder not found."}}), 404
                if not subject_key:
                    subject_key = fld["subject_key"]
                if not department:
                    department = fld["department"]

            unique_title = _dedupe_title(conn, student_id, folder_id, title, table="notebook_items")
            doc_id = f"nb-doc-{uuid.uuid4().hex[:12]}"
            now = _now_iso()
            conn.execute(
                """
                INSERT INTO notebook_items
                  (id, owner_id, folder_id, item_type, title, mime_type, file_ext, size_bytes, storage_key,
                   content_html, content_text, tabs_json, active_tab_id, page_mode, subject_key, department, revision, is_starred, is_trashed,
                   last_opened_at, created_at, updated_at)
                VALUES (?, ?, ?, 'document', ?, 'application/vnd.ngis-doc', 'ngdoc', ?, '', ?, ?, ?, ?, ?, ?, ?, 1, 0, 0, ?, ?, ?)
                """,
                (doc_id, student_id, folder_id, unique_title, size_bytes, clean_html, plain_text, tabs_json, active_tab_id, page_mode, subject_key, department, now, now, now),
            )
            conn.execute(
                """
                INSERT INTO notebook_revisions (id, item_id, owner_id, revision, title, content_html, content_text, tabs_json, active_tab_id, size_bytes, created_at)
                VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?)
                """,
                (f"nb-rev-{uuid.uuid4().hex[:12]}", doc_id, student_id, unique_title, clean_html, plain_text, tabs_json, active_tab_id, size_bytes, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ?", (doc_id,)).fetchone()
            folder_names = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM notebook_folders WHERE owner_id = ?", (student_id,)).fetchall()}
            resp_data = _enrich_item_tabs(_serialize_item(row, folder_names=folder_names, include_content=True), row, include_content=True)
            return jsonify({"success": True, "data": resp_data}), 201
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/items/<item_id>", methods=["GET"])
def api_get_item(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Document or file not found."}}), 404

            now = _now_iso()
            conn.execute("UPDATE notebook_items SET last_opened_at = ? WHERE id = ? AND owner_id = ?", (now, item_id, student_id))
            conn.commit()
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ?", (item_id,)).fetchone()

            folder_names = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM notebook_folders WHERE owner_id = ?", (student_id,)).fetchall()}
            data = _enrich_item_tabs(_serialize_item(row, folder_names=folder_names, include_content=True), row, include_content=True)
            data["breadcrumbs"] = _folder_breadcrumbs(conn, student_id, row["folder_id"])
            data["storage"] = _storage_summary(conn, student_id)
            return jsonify({"success": True, "data": data})
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/items/<item_id>", methods=["PUT", "PATCH"])
def api_update_item(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    body = request.get_json(silent=True) or {}

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Item not found."}}), 404

            current_rev = int(row["revision"] or 1)
            expected_rev = body.get("expected_revision")
            if expected_rev is not None and int(expected_rev) != current_rev:
                return jsonify({
                    "error": {
                        "code": "REVISION_CONFLICT",
                        "message": "A newer saved version exists from another device or tab. Reload or merge before saving.",
                        "server_revision": current_rev,
                        "server_updated_at": row["updated_at"],
                    }
                }), 409

            title = row["title"]
            if "title" in body:
                cand = _safe_filename(str(body.get("title") or "").strip())
                if not cand:
                    return jsonify({"error": {"code": "VALIDATION_ERROR", "message": "Title cannot be empty."}}), 400
                title = cand

            folder_id = row["folder_id"]
            subject_key = row["subject_key"]
            department = row["department"]
            if "folder_id" in body:
                new_fid = (body.get("folder_id") or "").strip() or None
                if new_fid:
                    fld = conn.execute(
                        "SELECT id, subject_key, department FROM notebook_folders WHERE id = ? AND owner_id = ? AND is_trashed = 0",
                        (new_fid, student_id),
                    ).fetchone()
                    if not fld:
                        return jsonify({"error": {"code": "NOT_FOUND", "message": "Destination folder not found."}}), 404
                    if fld["subject_key"]:
                        subject_key = fld["subject_key"]
                    if fld["department"]:
                        department = fld["department"]
                folder_id = new_fid

            is_starred = int(row["is_starred"])
            if "is_starred" in body:
                is_starred = 1 if body["is_starred"] else 0

            page_mode = row["page_mode"]
            if body.get("page_mode") in ("page", "continuous"):
                page_mode = body["page_mode"]

            clean_html = row["content_html"]
            plain_text = row["content_text"]
            row_keys = row.keys() if hasattr(row, "keys") else ()
            tabs_json = row["tabs_json"] if "tabs_json" in row_keys else ""
            active_tab_id = (row["active_tab_id"] if "active_tab_id" in row_keys else "") or "tab-1"
            size_bytes = int(row["size_bytes"] or 0)
            content_changed = False

            if row["item_type"] == "document" and ("tabs" in body or "content_html" in body or "active_tab_id" in body):
                existing_tabs, cur_active = _parse_item_tabs(row, include_content=True)
                req_active = str(body.get("active_tab_id") or cur_active or "tab-1").strip()
                if "tabs" in body and isinstance(body.get("tabs"), list) and len(body.get("tabs")) > 0:
                    raw_tabs = body.get("tabs")
                    fallback_h = "<p><br></p>"
                else:
                    raw_html = body.get("content_html") if "content_html" in body else row["content_html"]
                    raw_tabs = []
                    replaced = False
                    for t in existing_tabs:
                        if t["id"] == req_active:
                            raw_tabs.append({"id": t["id"], "title": t["title"], "content_html": raw_html or "<p><br></p>"})
                            replaced = True
                        else:
                            raw_tabs.append(t)
                    if not replaced:
                        raw_tabs.append({"id": req_active, "title": "Tab 1", "content_html": raw_html or "<p><br></p>"})
                    fallback_h = raw_html or "<p><br></p>"

                sanitized_tabs, next_active, cand_html, cand_text, new_size = _sanitize_tabs_payload(
                    raw_tabs, fallback_html=fallback_h, fallback_active_id=req_active
                )
                # Guard against accidental empty wipe over substantive document unless explicitly allowed
                if len(row["content_text"] or "") > 120 and len(cand_text) == 0 and not body.get("allow_empty"):
                    return jsonify({
                        "error": {
                            "code": "EMPTY_OVERWRITE_BLOCKED",
                            "message": "Prevented accidental blank save over existing document content.",
                        }
                    }), 409

                quota, _ = _get_limits()
                storage = _storage_summary(conn, student_id)
                if storage["used_bytes"] - size_bytes + new_size > quota:
                    return jsonify({"error": {"code": "QUOTA_EXCEEDED", "message": "Storage quota exceeded."}}), 413

                next_tabs_json = _nb_json.dumps(sanitized_tabs, ensure_ascii=False)
                if cand_html != row["content_html"] or next_tabs_json != tabs_json or title != row["title"] or next_active != active_tab_id:
                    content_changed = True
                clean_html = cand_html
                plain_text = cand_text
                tabs_json = next_tabs_json
                active_tab_id = next_active
                size_bytes = new_size

            now = _now_iso()
            next_rev = current_rev + 1 if content_changed or "content_html" in body or "tabs" in body else current_rev
            conn.execute(
                """
                UPDATE notebook_items
                SET title = ?, folder_id = ?, subject_key = ?, department = ?, page_mode = ?,
                    content_html = ?, content_text = ?, tabs_json = ?, active_tab_id = ?, size_bytes = ?, is_starred = ?,
                    revision = ?, updated_at = ?
                WHERE id = ? AND owner_id = ?
                """,
                (title, folder_id, subject_key, department, page_mode, clean_html, plain_text, tabs_json, active_tab_id, size_bytes, is_starred, next_rev, now, item_id, student_id),
            )

            # Create meaningful revision snapshot (every explicit checkpoint or >= 45s / major length delta)
            if row["item_type"] == "document" and content_changed:
                last_rev = conn.execute(
                    "SELECT created_at, content_text FROM notebook_revisions WHERE item_id = ? ORDER BY revision DESC LIMIT 1",
                    (item_id,),
                ).fetchone()
                should_snapshot = bool(body.get("create_checkpoint"))
                if not last_rev:
                    should_snapshot = True
                else:
                    try:
                        prev_dt = datetime.strptime(last_rev["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                        age_sec = (datetime.now(timezone.utc) - prev_dt).total_seconds()
                        char_delta = abs(len(plain_text) - len(last_rev["content_text"] or ""))
                        if age_sec >= 45 or char_delta >= 120:
                            should_snapshot = True
                    except Exception:
                        should_snapshot = True

                if should_snapshot:
                    conn.execute(
                        """
                        INSERT INTO notebook_revisions (id, item_id, owner_id, revision, title, content_html, content_text, tabs_json, active_tab_id, size_bytes, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (f"nb-rev-{uuid.uuid4().hex[:12]}", item_id, student_id, next_rev, title, clean_html, plain_text, tabs_json, active_tab_id, size_bytes, now),
                    )
                    # Prune older revisions beyond retention cap
                    conn.execute(
                        """
                        DELETE FROM notebook_revisions
                        WHERE item_id = ? AND owner_id = ? AND id NOT IN (
                          SELECT id FROM notebook_revisions WHERE item_id = ? ORDER BY revision DESC LIMIT ?
                        )
                        """,
                        (item_id, student_id, item_id, MAX_REVISIONS_PER_DOC),
                    )

            conn.commit()
            updated = conn.execute("SELECT * FROM notebook_items WHERE id = ?", (item_id,)).fetchone()
            folder_names = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM notebook_folders WHERE owner_id = ?", (student_id,)).fetchall()}
            resp_data = _enrich_item_tabs(_serialize_item(updated, folder_names=folder_names, include_content=False), updated, include_content=False)
            resp_data["storage"] = _storage_summary(conn, student_id)
            return jsonify({"success": True, "data": resp_data})
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/items/<item_id>/duplicate", methods=["POST"])
def api_duplicate_item(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ? AND is_trashed = 0", (item_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Item not found."}}), 404

            size_bytes = int(row["size_bytes"] or 0)
            quota, _ = _get_limits()
            storage = _storage_summary(conn, student_id)
            if storage["used_bytes"] + size_bytes > quota:
                return jsonify({"error": {"code": "QUOTA_EXCEEDED", "message": "Insufficient storage quota to duplicate this file."}}), 413

            stem, ext = os.path.splitext(row["title"])
            copy_title = _dedupe_title(conn, student_id, row["folder_id"], f"Copy of {stem}{ext}")
            new_id = f"nb-{'doc' if row['item_type'] == 'document' else 'file'}-{uuid.uuid4().hex[:12]}"
            new_storage_key = ""

            if row["item_type"] == "file" and row["storage_key"]:
                src = _resolve_private_file(student_id, row["storage_key"])
                if not src or not src.exists():
                    return jsonify({"error": {"code": "NOT_FOUND", "message": "Source file data missing from storage."}}), 404
                new_storage_key = f"{uuid.uuid4().hex}.{row['file_ext']}"
                dst = _resolve_private_file(student_id, new_storage_key)
                if not dst:
                    return jsonify({"error": {"code": "SERVER_ERROR", "message": "Invalid destination storage path."}}), 500
                shutil.copy2(src, dst)

            now = _now_iso()
            row_keys = row.keys() if hasattr(row, "keys") else ()
            copy_tabs_json = row["tabs_json"] if "tabs_json" in row_keys else ""
            copy_active_tab = row["active_tab_id"] if "active_tab_id" in row_keys else ""
            conn.execute(
                """
                INSERT INTO notebook_items
                  (id, owner_id, folder_id, item_type, title, mime_type, file_ext, size_bytes, storage_key,
                   content_html, content_text, tabs_json, active_tab_id, page_mode, subject_key, department, revision, is_starred, is_trashed,
                   last_opened_at, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0, 0, ?, ?, ?)
                """,
                (
                    new_id, student_id, row["folder_id"], row["item_type"], copy_title, row["mime_type"],
                    row["file_ext"], size_bytes, new_storage_key, row["content_html"], row["content_text"],
                    copy_tabs_json, copy_active_tab, row["page_mode"], row["subject_key"], row["department"], now, now, now,
                ),
            )
            if row["item_type"] == "document":
                conn.execute(
                    "INSERT INTO notebook_revisions (id, item_id, owner_id, revision, title, content_html, content_text, tabs_json, active_tab_id, size_bytes, created_at) VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?)",
                    (f"nb-rev-{uuid.uuid4().hex[:12]}", new_id, student_id, copy_title, row["content_html"], row["content_text"], copy_tabs_json, copy_active_tab, size_bytes, now),
                )
            conn.commit()
            created = conn.execute("SELECT * FROM notebook_items WHERE id = ?", (new_id,)).fetchone()
            folder_names = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM notebook_folders WHERE owner_id = ?", (student_id,)).fetchall()}
            resp_data = _enrich_item_tabs(_serialize_item(created, folder_names=folder_names), created, include_content=False)
            return jsonify({"success": True, "data": resp_data}), 201
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/items/<item_id>", methods=["DELETE"])
def api_delete_item(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    permanent = request.args.get("permanent") in ("1", "true", "yes")

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Item not found."}}), 404

            if permanent:
                if row["storage_key"]:
                    p = _resolve_private_file(student_id, row["storage_key"])
                    if p and p.exists():
                        try:
                            p.unlink()
                        except OSError:
                            pass
                conn.execute("DELETE FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id))
                conn.commit()
                return jsonify({"success": True, "deleted": True, "storage": _storage_summary(conn, student_id)})

            now = _now_iso()
            conn.execute(
                "UPDATE notebook_items SET is_trashed = 1, trashed_at = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
                (now, now, item_id, student_id),
            )
            conn.commit()
            return jsonify({"success": True, "trashed": True, "storage": _storage_summary(conn, student_id)})
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/items/<item_id>/restore", methods=["POST"])
def api_restore_item(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not row:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Item not found."}}), 404

            folder_id = row["folder_id"]
            if folder_id:
                f = conn.execute("SELECT is_trashed FROM notebook_folders WHERE id = ? AND owner_id = ?", (folder_id, student_id)).fetchone()
                if not f or int(f["is_trashed"] or 0) == 1:
                    folder_id = None

            now = _now_iso()
            conn.execute(
                "UPDATE notebook_items SET is_trashed = 0, trashed_at = NULL, folder_id = ?, updated_at = ? WHERE id = ? AND owner_id = ?",
                (folder_id, now, item_id, student_id),
            )
            conn.commit()
            return jsonify({"success": True, "restored": True})
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/trash/empty", methods=["POST"])
def api_empty_trash():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            files = conn.execute(
                "SELECT storage_key FROM notebook_items WHERE owner_id = ? AND is_trashed = 1 AND storage_key != ''",
                (student_id,),
            ).fetchall()
            for f in files:
                p = _resolve_private_file(student_id, f["storage_key"])
                if p and p.exists():
                    try:
                        p.unlink()
                    except OSError:
                        pass
            conn.execute("DELETE FROM notebook_items WHERE owner_id = ? AND is_trashed = 1", (student_id,))
            conn.execute("DELETE FROM notebook_folders WHERE owner_id = ? AND is_trashed = 1", (student_id,))
            conn.commit()
            return jsonify({"success": True, "emptied": True, "storage": _storage_summary(conn, student_id)})
        finally:
            conn.close()


# ── API Endpoints: Version History ──────────────────────────────────────

@notebook_bp.route("/api/notebook/items/<item_id>/revisions", methods=["GET"])
def api_list_revisions(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            item = conn.execute("SELECT id, title, revision FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not item:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Document not found."}}), 404
            rows = conn.execute(
                "SELECT id, revision, title, content_html, content_text, size_bytes, created_at FROM notebook_revisions WHERE item_id = ? AND owner_id = ? ORDER BY revision DESC LIMIT ?",
                (item_id, student_id, MAX_REVISIONS_PER_DOC),
            ).fetchall()
            revs = [
                {
                    "id": r["id"],
                    "revision": int(r["revision"]),
                    "title": r["title"],
                    "content_html": r["content_html"],
                    "excerpt": (r["content_text"] or "")[:160],
                    "size_bytes": int(r["size_bytes"] or 0),
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
            return jsonify({"success": True, "data": {"current_revision": int(item["revision"]), "revisions": revs}})
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/items/<item_id>/revisions/<rev_id>/restore", methods=["POST"])
def api_restore_revision(item_id: str, rev_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    with _LOCK:
        conn = _get_conn()
        try:
            item = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not item:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Document not found."}}), 404
            rev = conn.execute("SELECT * FROM notebook_revisions WHERE id = ? AND item_id = ? AND owner_id = ?", (rev_id, item_id, student_id)).fetchone()
            if not rev:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Revision not found."}}), 404

            now = _now_iso()
            # Snapshot current state first so restoring never silently destroys current edits
            cur_rev_num = int(item["revision"] or 1)
            item_keys = item.keys() if hasattr(item, "keys") else ()
            rev_keys = rev.keys() if hasattr(rev, "keys") else ()
            cur_tabs_json = item["tabs_json"] if "tabs_json" in item_keys else ""
            cur_active_tab = item["active_tab_id"] if "active_tab_id" in item_keys else ""
            rev_tabs_json = rev["tabs_json"] if "tabs_json" in rev_keys else ""
            rev_active_tab = rev["active_tab_id"] if "active_tab_id" in rev_keys else ""
            conn.execute(
                """
                INSERT INTO notebook_revisions (id, item_id, owner_id, revision, title, content_html, content_text, tabs_json, active_tab_id, size_bytes, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (f"nb-rev-{uuid.uuid4().hex[:12]}", item_id, student_id, cur_rev_num, item["title"], item["content_html"], item["content_text"], cur_tabs_json, cur_active_tab, int(item["size_bytes"] or 0), now),
            )
            new_rev_num = cur_rev_num + 1
            conn.execute(
                """
                UPDATE notebook_items
                SET title = ?, content_html = ?, content_text = ?, tabs_json = ?, active_tab_id = ?, size_bytes = ?, revision = ?, updated_at = ?
                WHERE id = ? AND owner_id = ?
                """,
                (rev["title"], rev["content_html"], rev["content_text"], rev_tabs_json, rev_active_tab, int(rev["size_bytes"] or 0), new_rev_num, now, item_id, student_id),
            )
            conn.commit()
            updated = conn.execute("SELECT * FROM notebook_items WHERE id = ?", (item_id,)).fetchone()
            return jsonify({"success": True, "data": _enrich_item_tabs(_serialize_item(updated, include_content=True), updated, include_content=True)})
        finally:
            conn.close()


# ── API Endpoints: Private File Upload, Streaming & Download ────────────

def _ensure_relative_folder_path(conn: sqlite3.Connection, owner_id: str, base_folder_id: str | None, rel_dir: str, subject_key: str, department: str) -> str | None:
    cur_parent = base_folder_id
    parts = [p.strip() for p in rel_dir.replace("\\", "/").split("/") if p.strip() and p.strip() not in (".", "..")]
    now = _now_iso()
    for seg in parts:
        clean_seg = _safe_filename(seg)[:100]
        if cur_parent is None:
            existing = conn.execute(
                "SELECT id FROM notebook_folders WHERE owner_id = ? AND parent_id IS NULL AND LOWER(name) = ? AND is_trashed = 0",
                (owner_id, clean_seg.lower()),
            ).fetchone()
        else:
            existing = conn.execute(
                "SELECT id FROM notebook_folders WHERE owner_id = ? AND parent_id = ? AND LOWER(name) = ? AND is_trashed = 0",
                (owner_id, cur_parent, clean_seg.lower()),
            ).fetchone()
        if existing:
            cur_parent = existing["id"]
        else:
            fid = f"nb-fld-{uuid.uuid4().hex[:12]}"
            conn.execute(
                """
                INSERT INTO notebook_folders
                  (id, owner_id, parent_id, name, kind, subject_key, department, icon_key, color_token, is_starred, is_trashed, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'folder', ?, ?, 'folder', 'forest', 0, 0, ?, ?)
                """,
                (fid, owner_id, cur_parent, clean_seg, subject_key, department, now, now),
            )
            cur_parent = fid
    return cur_parent


@notebook_bp.route("/api/notebook/upload", methods=["POST"])
def api_upload_file():
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])

    if "file" not in request.files:
        return jsonify({"error": {"code": "VALIDATION_ERROR", "message": "No file attached."}}), 400
    fobj = request.files["file"]
    if not fobj or not fobj.filename:
        return jsonify({"error": {"code": "VALIDATION_ERROR", "message": "Uploaded filename is empty."}}), 400

    orig_name = _safe_filename(fobj.filename)
    if "." not in orig_name:
        return jsonify({"error": {"code": "UNSUPPORTED_TYPE", "message": "File must have an approved academic extension."}}), 400
    ext = orig_name.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"error": {"code": "UNSUPPORTED_TYPE", "message": f"Unsupported file type .{ext}. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}."}}), 400

    raw_bytes = fobj.read()
    quota, max_upload = _get_limits()
    if len(raw_bytes) > max_upload:
        return jsonify({"error": {"code": "FILE_TOO_LARGE", "message": f"File exceeds the {max_upload // (1024 * 1024)} MB per-file upload limit."}}), 413

    magic_err = _validate_upload_bytes(ext, raw_bytes)
    if magic_err:
        return jsonify({"error": {"code": "INVALID_FILE_CONTENT", "message": magic_err}}), 400

    folder_id = (request.form.get("folder_id") or "").strip() or None
    relative_path = (request.form.get("relative_path") or "").strip()
    subject_key = (request.form.get("subject_key") or "").strip()[:80]
    department = (request.form.get("department") or "").strip()[:80]

    with _LOCK:
        conn = _get_conn()
        try:
            storage = _storage_summary(conn, student_id)
            if storage["used_bytes"] + len(raw_bytes) > quota:
                return jsonify({"error": {"code": "QUOTA_EXCEEDED", "message": "Storage quota exceeded. Empty Trash or delete unused files first."}}), 413

            target_folder_id = folder_id
            if target_folder_id:
                fld = conn.execute(
                    "SELECT id, subject_key, department FROM notebook_folders WHERE id = ? AND owner_id = ? AND is_trashed = 0",
                    (target_folder_id, student_id),
                ).fetchone()
                if not fld:
                    return jsonify({"error": {"code": "NOT_FOUND", "message": "Destination folder not found."}}), 404
                if not subject_key:
                    subject_key = fld["subject_key"]
                if not department:
                    department = fld["department"]

            if relative_path and "/" in relative_path.replace("\\", "/"):
                rel_dir = os.path.dirname(relative_path.replace("\\", "/"))
                if rel_dir:
                    target_folder_id = _ensure_relative_folder_path(conn, student_id, target_folder_id, rel_dir, subject_key, department)

            unique_title = _dedupe_title(conn, student_id, target_folder_id, orig_name, table="notebook_items")
            item_id = f"nb-file-{uuid.uuid4().hex[:12]}"
            storage_key = f"{uuid.uuid4().hex}.{ext}"
            dest = _resolve_private_file(student_id, storage_key)
            if not dest:
                return jsonify({"error": {"code": "SERVER_ERROR", "message": "Invalid storage path."}}), 500
            dest.write_bytes(raw_bytes)

            extracted_text = ""
            if ext == "txt":
                extracted_text = raw_bytes[:120000].decode("utf-8", errors="replace")

            mime_type = MIME_BY_EXT.get(ext, mimetypes.guess_type(unique_title)[0] or "application/octet-stream")
            now = _now_iso()
            conn.execute(
                """
                INSERT INTO notebook_items
                  (id, owner_id, folder_id, item_type, title, mime_type, file_ext, size_bytes, storage_key,
                   content_html, content_text, page_mode, subject_key, department, revision, is_starred, is_trashed,
                   last_opened_at, created_at, updated_at)
                VALUES (?, ?, ?, 'file', ?, ?, ?, ?, ?, '', ?, 'page', ?, ?, 1, 0, 0, ?, ?, ?)
                """,
                (item_id, student_id, target_folder_id, unique_title, mime_type, ext, len(raw_bytes), storage_key, extracted_text, subject_key, department, now, now, now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ?", (item_id,)).fetchone()
            folder_names = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM notebook_folders WHERE owner_id = ?", (student_id,)).fetchall()}
            data = _serialize_item(row, folder_names=folder_names)
            data["storage"] = _storage_summary(conn, student_id)
            return jsonify({"success": True, "data": data}), 201
        finally:
            conn.close()


@notebook_bp.route("/api/notebook/files/<item_id>/content", methods=["GET"])
@notebook_bp.route("/api/notebook/files/<item_id>/download", methods=["GET"])
def api_serve_private_file(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    as_download = request.path.endswith("/download") or request.args.get("download") in ("1", "true")

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not row or row["item_type"] != "file" or not row["storage_key"]:
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Uploaded file not found."}}), 404
            path = _resolve_private_file(student_id, row["storage_key"])
            if not path or not path.exists():
                return jsonify({"error": {"code": "NOT_FOUND", "message": "File payload missing on disk."}}), 404
            mime = row["mime_type"] or "application/octet-stream"
            resp = send_file(path, mimetype=mime, as_attachment=as_download, download_name=row["title"])
            resp.headers["X-Content-Type-Options"] = "nosniff"
            resp.headers["Cache-Control"] = "private, no-store"
            return resp
        finally:
            conn.close()


# ── API Endpoints: Export (PDF / TXT / DOCX) ────────────────────────────

def _inline_private_images_for_pdf(conn: sqlite3.Connection, owner_id: str, html_str: str) -> str:
    """Embed authorized private notebook images cleanly as base64 data URIs for headless PDF rendering."""
    pattern = re.compile(r'src="/api/notebook/files/(nb-file-[a-zA-Z0-9_-]+)/content"')

    def repl(m: re.Match) -> str:
        fid = m.group(1)
        row = conn.execute(
            "SELECT storage_key, mime_type, file_ext FROM notebook_items WHERE id = ? AND owner_id = ?",
            (fid, owner_id),
        ).fetchone()
        if not row or not row["storage_key"]:
            return m.group(0)
        p = _resolve_private_file(owner_id, row["storage_key"])
        if not p or not p.exists():
            return m.group(0)
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        mime = row["mime_type"] or f"image/{row['file_ext']}"
        return f'src="data:{mime};base64,{b64}"'

    return pattern.sub(repl, html_str)


def _find_edge_binary() -> str | None:
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def _render_html_to_pdf_bytes(title: str, body_html: str) -> bytes:
    """Render multilingual HTML (Khmer, Chinese, English, equations, tables, images) into a valid PDF."""
    full_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  @page {{ size: A4; margin: 18mm 18mm 20mm 18mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Plus Jakarta Sans", "Kantumruy Pro", "Khmer OS", "Khmer OS Battambang", "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
    color: #1f2923;
    font-size: 11.5pt;
    line-height: 1.65;
    margin: 0;
  }}
  .doc-head {{ border-bottom: 1px solid #d5e0d8; padding-bottom: 10px; margin-bottom: 18px; }}
  .doc-title {{ font-size: 20pt; font-weight: 500; margin: 0 0 4px 0; color: #176B45; }}
  .doc-meta {{ font-size: 9pt; color: #64746A; }}
  h1 {{ font-size: 17pt; font-weight: 500; margin: 16px 0 8px; color: #1a241e; }}
  h2 {{ font-size: 14pt; font-weight: 500; margin: 14px 0 6px; color: #1a241e; }}
  h3 {{ font-size: 12pt; font-weight: 500; margin: 12px 0 4px; color: #1a241e; }}
  p {{ margin: 0 0 8px 0; }}
  ul, ol {{ margin: 6px 0 10px 22px; padding: 0; }}
  blockquote {{ border-left: 3px solid #176B45; padding: 4px 12px; margin: 10px 0; color: #47554d; background: #f7f9f7; }}
  pre, code {{ font-family: Consolas, monospace; background: #f3f6f4; border-radius: 4px; padding: 2px 5px; font-size: 10pt; }}
  pre {{ padding: 10px 12px; overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0; }}
  th, td {{ border: 1px solid #cfd9d2; padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #f3f6f4; font-weight: 500; }}
  img {{ max-width: 100%; height: auto; border-radius: 4px; }}
  hr {{ border: 0; border-top: 1px solid #d5e0d8; margin: 14px 0; }}
  .ngis-page-break {{ page-break-before: always; border: 0; height: 0; overflow: hidden; }}
  .ngis-eq {{ display: inline-flex; align-items: center; gap: 3px; font-family: "Cambria Math", "Times New Roman", serif; padding: 1px 4px; background: #f7f9f7; border-radius: 4px; }}
  .ngis-eq-frac {{ display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle; font-size: 0.9em; line-height: 1.1; margin: 0 2px; }}
  .ngis-eq-num {{ border-bottom: 1px solid #1f2923; padding: 0 3px 1px; }}
  .ngis-eq-den {{ padding: 1px 3px 0; }}
  .ngis-eq-sqrt {{ display: inline-flex; align-items: center; }}
  .ngis-eq-radicand {{ border-top: 1px solid #1f2923; padding: 0 3px; }}
  .ngis-eq-matrix {{ display: inline-table; border-left: 1.5px solid #1f2923; border-right: 1.5px solid #1f2923; padding: 0 4px; margin: 0 2px; border-collapse: collapse; }}
  .ngis-eq-matrix td {{ border: 0; padding: 1px 5px; text-align: center; }}
  .ngis-attach-chip {{ display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border: 1px solid #d5e0d8; border-radius: 6px; background: #f7f9f7; color: #176B45; text-decoration: none; font-size: 10pt; }}
</style>
</head>
<body>
  <div class="doc-head">
    <div class="doc-title">{html.escape(title)}</div>
    <div class="doc-meta">NGIS Student Notebook &middot; Exported {datetime.now().strftime("%Y-%m-%d %H:%M")}</div>
  </div>
  <div class="doc-body">{body_html}</div>
</body>
</html>"""

    edge_bin = _find_edge_binary()
    if edge_bin:
        with tempfile.TemporaryDirectory() as tmpdir:
            html_path = Path(tmpdir) / "doc.html"
            pdf_path = Path(tmpdir) / "doc.pdf"
            html_path.write_text(full_html, encoding="utf-8")
            cmd = [
                edge_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}",
                html_path.as_uri(),
            ]
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25, check=False)
                if pdf_path.exists() and pdf_path.stat().st_size > 100:
                    return pdf_path.read_bytes()
            except Exception:
                pass

    # Fallback via FPDF Unicode
    import fpdf
    pdf = fpdf.FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    arial = r"C:\Windows\Fonts\arial.ttf"
    if os.path.exists(arial):
        pdf.add_font("NGISArial", "", arial, uni=True)
        pdf.set_font("NGISArial", "", 16)
    else:
        pdf.set_font("Helvetica", "", 16)
    pdf.cell(0, 10, title[:120], ln=True)
    pdf.ln(3)
    if os.path.exists(arial):
        pdf.set_font("NGISArial", "", 11)
    else:
        pdf.set_font("Helvetica", "", 11)
    _, plain = sanitize_notebook_html(body_html)
    for line in (plain or " ").splitlines():
        pdf.multi_cell(0, 6, line)
    raw = pdf.output(dest="S")
    return raw.encode("latin-1") if isinstance(raw, str) else bytes(raw)


class _DocxParagraphCollector(HTMLParser):
    """Parse sanitized document HTML into clean OOXML paragraphs & tables."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[dict[str, Any]] = []
        self.cur_runs: list[dict[str, Any]] = []
        self.bold = False
        self.italic = False
        self.underline = False
        self.block_style = "Normal"
        self.in_table = False
        self.cur_table: list[list[str]] = []
        self.cur_row: list[str] = []
        self.in_cell = False
        self.cell_buf: list[str] = []

    def _flush_para(self) -> None:
        if self.cur_runs:
            self.blocks.append({"type": "p", "style": self.block_style, "runs": list(self.cur_runs)})
            self.cur_runs.clear()
        self.block_style = "Normal"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        amap = {k.lower(): (v or "") for k, v in attrs}
        if t == "span" and "data-tex" in amap:
            text_eq = f" [Equation: {amap['data-tex']}] "
            if self.in_cell:
                self.cell_buf.append(text_eq)
            else:
                self.cur_runs.append({"text": text_eq, "b": False, "i": True, "u": False})
            return
        if t in ("h1", "h2", "h3"):
            self._flush_para()
            self.block_style = {"h1": "Heading1", "h2": "Heading2", "h3": "Heading3"}[t]
        elif t in ("p", "div", "blockquote", "pre"):
            self._flush_para()
        elif t == "li":
            self._flush_para()
            self.cur_runs.append({"text": "• ", "b": False, "i": False, "u": False})
        elif t in ("strong", "b"):
            self.bold = True
        elif t in ("em", "i"):
            self.italic = True
        elif t == "u":
            self.underline = True
        elif t == "br":
            if self.in_cell:
                self.cell_buf.append(" ")
            else:
                self.cur_runs.append({"text": "\n", "b": False, "i": False, "u": False})
        elif t == "table":
            self._flush_para()
            self.in_table = True
            self.cur_table = []
        elif t == "tr" and self.in_table:
            self.cur_row = []
        elif t in ("td", "th") and self.in_table:
            self.in_cell = True
            self.cell_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("strong", "b"):
            self.bold = False
        elif t in ("em", "i"):
            self.italic = False
        elif t == "u":
            self.underline = False
        elif t in ("h1", "h2", "h3", "p", "div", "li", "blockquote", "pre"):
            self._flush_para()
        elif t in ("td", "th") and self.in_cell:
            self.in_cell = False
            self.cur_row.append("".join(self.cell_buf).strip())
        elif t == "tr" and self.in_table:
            if self.cur_row:
                self.cur_table.append(self.cur_row)
        elif t == "table" and self.in_table:
            self.in_table = False
            if self.cur_table:
                self.blocks.append({"type": "table", "rows": self.cur_table})

    def handle_data(self, data: str) -> None:
        if not data:
            return
        if self.in_cell:
            self.cell_buf.append(data)
        else:
            self.cur_runs.append({"text": data, "b": self.bold, "i": self.italic, "u": self.underline})


def _build_docx_bytes(title: str, body_html: str) -> bytes:
    """Build a valid OOXML .docx archive using Python stdlib zipfile."""
    parser = _DocxParagraphCollector()
    parser.feed(body_html)
    parser.close()
    parser._flush_para()

    from xml.sax.saxutils import escape as xesc

    body_xml: list[str] = [
        f'<w:p><w:pPr><w:pStyle w:val="Title"/></w:pPr><w:r><w:t xml:space="preserve">{xesc(title)}</w:t></w:r></w:p>'
    ]
    for blk in parser.blocks:
        if blk["type"] == "p":
            style_xml = f'<w:pPr><w:pStyle w:val="{blk["style"]}"/></w:pPr>' if blk["style"] != "Normal" else ""
            runs_xml = []
            for r in blk["runs"]:
                rpr_parts = []
                if r["b"]:
                    rpr_parts.append("<w:b/>")
                if r["i"]:
                    rpr_parts.append("<w:i/>")
                if r["u"]:
                    rpr_parts.append('<w:u w:val="single"/>')
                rpr = f"<w:rPr>{''.join(rpr_parts)}</w:rPr>" if rpr_parts else ""
                runs_xml.append(f'<w:r>{rpr}<w:t xml:space="preserve">{xesc(r["text"])}</w:t></w:r>')
            body_xml.append(f"<w:p>{style_xml}{''.join(runs_xml)}</w:p>")
        elif blk["type"] == "table":
            rows_xml = []
            for row in blk["rows"]:
                cells_xml = "".join(
                    f'<w:tc><w:p><w:r><w:t xml:space="preserve">{xesc(c)}</w:t></w:r></w:p></w:tc>'
                    for c in row
                )
                rows_xml.append(f"<w:tr>{cells_xml}</w:tr>")
            body_xml.append(f'<w:tbl><w:tblPr><w:tblBorders><w:top w:val="single" w:sz="4" w:color="CBD5E1"/><w:bottom w:val="single" w:sz="4" w:color="CBD5E1"/><w:left w:val="single" w:sz="4" w:color="CBD5E1"/><w:right w:val="single" w:sz="4" w:color="CBD5E1"/><w:insideH w:val="single" w:sz="4" w:color="CBD5E1"/><w:insideV w:val="single" w:sz="4" w:color="CBD5E1"/></w:tblBorders></w:tblPr>{"".join(rows_xml)}</w:tbl>')

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:body>{"".join(body_xml)}<w:sectPr/></w:body></w:document>'
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
        '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:rPr><w:sz w:val="36"/><w:b/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:rPr><w:sz w:val="30"/><w:b/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:rPr><w:sz w:val="26"/><w:b/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:rPr><w:sz w:val="22"/><w:b/></w:rPr></w:style>'
        '</w:styles>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types.encode("utf-8"))
        zf.writestr("_rels/.rels", rels.encode("utf-8"))
        zf.writestr("word/_rels/document.xml.rels", doc_rels.encode("utf-8"))
        zf.writestr("word/document.xml", document_xml.encode("utf-8"))
        zf.writestr("word/styles.xml", styles_xml.encode("utf-8"))
    return buf.getvalue()


@notebook_bp.route("/api/notebook/items/<item_id>/export", methods=["GET"])
def api_export_document(item_id: str):
    user, err = _require_notebook_student()
    if err:
        return err
    student_id = str(user["id"])
    fmt = (request.args.get("format") or "pdf").strip().lower()
    if fmt not in ("pdf", "txt", "docx"):
        return jsonify({"error": {"code": "UNSUPPORTED_EXPORT", "message": "Supported export formats: pdf, txt, docx."}}), 400

    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT * FROM notebook_items WHERE id = ? AND owner_id = ?", (item_id, student_id)).fetchone()
            if not row or row["item_type"] != "document":
                return jsonify({"error": {"code": "NOT_FOUND", "message": "Native document not found."}}), 404
            title = row["title"] or "Document"
            tab_id_param = (request.args.get("tab_id") or "").strip()
            tabs, _ = _parse_item_tabs(row, include_content=True)
            if tab_id_param:
                matched = [t for t in tabs if t["id"] == tab_id_param]
                if matched:
                    tabs = matched
            if len(tabs) > 1:
                stitched_html = "\n<hr>\n".join(
                    f'<section class="nb-export-tab"><h2>{html.escape(t["title"])}</h2>\n{t["content_html"] or "<p></p>"}</section>'
                    for t in tabs
                )
                plain_text = "\n\n".join(
                    f"## {t['title']}\n{t.get('content_text', '')}" for t in tabs
                ).strip()
            else:
                stitched_html = (tabs[0].get("content_html") if tabs else row["content_html"]) or "<p></p>"
                plain_text = (tabs[0].get("content_text") if tabs else row["content_text"]) or ""
            body_html = _inline_private_images_for_pdf(conn, student_id, stitched_html)
        finally:
            conn.close()

    stem = re.sub(r"[^a-zA-Z0-9\u1780-\u17FF\u4E00-\u9FFF._ -]", "_", title).strip() or "document"

    if fmt == "txt":
        txt_bytes = f"{title}\n{'=' * min(60, len(title))}\n\n{plain_text}\n".encode("utf-8")
        resp = send_file(io.BytesIO(txt_bytes), mimetype="text/plain; charset=utf-8", as_attachment=True, download_name=f"{stem}.txt")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    if fmt == "docx":
        docx_bytes = _build_docx_bytes(title, body_html)
        resp = send_file(
            io.BytesIO(docx_bytes),
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            as_attachment=True,
            download_name=f"{stem}.docx",
        )
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp

    pdf_bytes = _render_html_to_pdf_bytes(title, body_html)
    resp = send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf", as_attachment=True, download_name=f"{stem}.pdf")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ── Search Integration Helper (called by search_engine_api.py) ──────────

def search_student_notebook(user: dict[str, Any] | None, query: str) -> list[dict[str, Any]]:
    """Search ONLY the authenticated student's own private folders, notebooks & files."""
    if not user or (user.get("role") or "").lower() != "student":
        return []
    student_id = str(user.get("id") or "").strip()
    if not student_id or not query:
        return []

    like = f"%{query.lower()}%"
    results: list[dict[str, Any]] = []
    with _LOCK:
        conn = _get_conn()
        try:
            items = conn.execute(
                """
                SELECT id, title, item_type, file_ext, department, updated_at
                FROM notebook_items
                WHERE owner_id = ? AND is_trashed = 0
                  AND (LOWER(title) LIKE ? OR LOWER(content_text) LIKE ? OR LOWER(department) LIKE ? OR LOWER(subject_key) LIKE ?)
                ORDER BY updated_at DESC LIMIT 8
                """,
                (student_id, like, like, like, like),
            ).fetchall()
            for r in items:
                results.append({
                    "id": r["id"],
                    "title": r["title"],
                    "meta": f"Student Notebook · {r['department'] or 'My Drive'} · {r['file_ext'].upper()}",
                    "category": "Student Notebook",
                    "categoryId": "notebook",
                    "url": f"/pages/student/student-notebook.html?item={r['id']}",
                    "icon": "file" if r["item_type"] == "file" else "book",
                    "icon3d": "notepad" if r["item_type"] == "document" else "documents",
                })

            folders = conn.execute(
                """
                SELECT id, name, kind, department
                FROM notebook_folders
                WHERE owner_id = ? AND is_trashed = 0
                  AND (LOWER(name) LIKE ? OR LOWER(department) LIKE ?)
                ORDER BY updated_at DESC LIMIT 5
                """,
                (student_id, like, like),
            ).fetchall()
            for f in folders:
                results.append({
                    "id": f["id"],
                    "title": f["name"],
                    "meta": f"Student Notebook · {'Subject Notebook' if f['kind'] != 'folder' else 'Folder'}",
                    "category": "Student Notebook",
                    "categoryId": "notebook",
                    "url": f"/pages/student/student-notebook.html?folder={f['id']}",
                    "icon": "folder",
                    "icon3d": "books" if f["kind"] != "folder" else "documents",
                })
        except Exception:
            pass
        finally:
            conn.close()
    return results
