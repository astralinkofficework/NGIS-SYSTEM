"""Bulk Student Academic Report Upload & Automatic Matching API.

Provides secure ZIP/folder ingestion, real-time stage progress tracking,
magic-byte validation, intelligent Unicode/ID/name student matching within
teacher-authorized scope, duplicate slot conflict detection, Principal-approval
submission, server-validated batch Undo, and temporary storage cleanup.
"""

from __future__ import annotations

import os
import re
import time
import uuid
import shutil
import zipfile
import threading
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path, PurePosixPath, PureWindowsPath
from flask import Blueprint, jsonify, request, send_file

bulk_reports_bp = Blueprint("bulk_reports", __name__)

ROOT = Path(__file__).resolve().parent
TMP_BULK_DIR = ROOT / ".data" / "tmp_bulk_reports"
TMP_BULK_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_REPORT_EXTS = {"pdf", "png", "jpg", "jpeg", "webp"}
MAX_FILES_PER_BATCH = 250
MAX_SINGLE_FILE_BYTES = 15 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED_BYTES = 250 * 1024 * 1024
MAX_ZIP_COMPRESSION_RATIO = 100
BATCH_TTL_SECONDS = 1800
BULK_UNDO_WINDOW_SECONDS = 12

_BATCH_LOCK = threading.RLock()
BULK_BATCHES: dict[str, dict] = {}
BULK_SUBMISSIONS: dict[str, dict] = {}
BULK_UNDO_LEDGER: dict[str, dict] = {}

_ACADEMIC_STOPWORDS = {
    "semester", "sem", "term", "quarter", "annual", "year", "full",
    "academic", "report", "reports", "card", "cards", "transcript",
    "transcripts", "official", "student", "grade", "class", "copy",
    "final", "midterm", "monthly", "signed", "v1", "v2", "v3",
    "english", "khmer", "chinese", "math", "mathematics", "science",
    "social", "cs", "ict", "s1", "s2", "t1", "t2", "q1", "q2", "q3", "q4",
}


def _srv():
    """Late-bind server module so Blueprint works whether run via server.py or __main__."""
    import sys
    if "server" in sys.modules:
        return sys.modules["server"]
    import server
    return server


def _cleanup_expired_batches() -> None:
    now = time.time()
    expired_ids = []
    with _BATCH_LOCK:
        for bid, b in list(BULK_BATCHES.items()):
            if now - b.get("updatedAtTs", b.get("createdAtTs", now)) > BATCH_TTL_SECONDS:
                expired_ids.append(bid)
        for bid in expired_ids:
            b = BULK_BATCHES.pop(bid, None)
            if b and b.get("tempDir"):
                shutil.rmtree(b["tempDir"], ignore_errors=True)
        for sid, sub in list(BULK_SUBMISSIONS.items()):
            if now - sub.get("createdAtTs", now) > BATCH_TTL_SECONDS:
                BULK_SUBMISSIONS.pop(sid, None)
        for uid, undo in list(BULK_UNDO_LEDGER.items()):
            if now - undo.get("createdAt", now) > BULK_UNDO_WINDOW_SECONDS + 30:
                BULK_UNDO_LEDGER.pop(uid, None)


def _normalize_class_code(raw: str) -> str:
    val = str(raw or "").strip()
    val = re.sub(r"^grade\s+", "", val, flags=re.I)
    val = re.sub(r"^cls-(?:eng-|khm-|chn-|art-|sci-)?", "", val, flags=re.I)
    return val.strip().upper()


def _authorized_students_for_scope(user: dict, class_grade: str) -> list[dict]:
    """Return authorized student records matching the teacher's class and campus."""
    srv = _srv()
    target_class = _normalize_class_code(class_grade)
    user_campus = (user.get("campus") or "Sen Sok").strip().lower()
    role = (user.get("role") or "").lower()

    out = []
    seen_ids = set()
    for st in srv.DB.get("students", []):
        if not isinstance(st, dict):
            continue
        sid = str(st.get("id") or "").strip()
        if not sid or sid in seen_ids:
            continue
        st_class = _normalize_class_code(st.get("class") or "")
        if target_class and target_class != "ALL" and st_class != target_class:
            continue
        st_campus = (st.get("campus") or "Sen Sok").strip().lower()
        if role == "teacher" and user_campus not in ("", "all campuses") and st_campus != user_campus:
            continue
        seen_ids.add(sid)
        out.append({
            "id": sid,
            "name": str(st.get("name") or sid).strip(),
            "nameKh": str(st.get("nameKh") or st.get("khmerName") or "").strip(),
            "grade": str(st.get("grade") or "Grade 10").strip(),
            "class": str(st.get("class") or target_class).strip(),
            "classLabel": f"Grade {st.get('class') or target_class}",
            "campus": str(st.get("campus") or "Sen Sok").strip(),
        })
    return out


def _authorized_classes_for_user(user: dict) -> list[dict]:
    srv = _srv()
    role = (user.get("role") or "").lower()
    classes = []
    seen = set()
    for cls in srv.DB.get("classes", []):
        name = str(cls.get("name") or cls.get("id") or "").strip()
        code = _normalize_class_code(name)
        if not code or code in seen:
            continue
        if role == "teacher" and not srv._teacher_can_class(user, code):
            continue
        seen.add(code)
        classes.append({"code": code, "label": name if name.lower().startswith("grade") else f"Grade {code}"})
    # Include any student classes if teacher has access
    for st in srv.DB.get("students", []):
        code = _normalize_class_code(st.get("class") or "")
        if not code or code in seen:
            continue
        if role == "teacher" and not srv._teacher_can_class(user, code):
            continue
        seen.add(code)
        classes.append({"code": code, "label": f"Grade {code}"})
    return classes


def _normalize_text_tokens(raw: str) -> tuple[str, list[str]]:
    """Normalize a filename stem or student name into clean lowercase tokens (Unicode-safe)."""
    text = unicodedata.normalize("NFC", str(raw or ""))
    # Strip academic year ranges like 2025-2026 or 2025–2026
    text = re.sub(r"\b20\d{2}\s*[-–_/]\s*20\d{2}\b", " ", text)
    # Strip class tokens like 10A, 11B, Grade 10A
    text = re.sub(r"\bgrade\s*\d{1,2}[a-z]?\b", " ", text, flags=re.I)
    text = re.sub(r"\b\d{1,2}[a-z]\b", " ", text, flags=re.I)
    # Replace punctuation/separators with spaces (preserve Khmer & Latin letters/digits)
    text = re.sub(r"[_\-./\\()\[\],:;·•]+", " ", text)
    raw_tokens = [t.strip().lower() for t in text.split() if t.strip()]
    # Strip academic year/semester suffix digits (e.g. "Semester 1", "Term 2"),
    # standalone years, and academic stopwords — but never a full ID token.
    filtered = [
        t for t in raw_tokens
        if t not in _ACADEMIC_STOPWORDS
        and not re.fullmatch(r"20\d{2}", t)
        and not re.fullmatch(r"\d{1,2}", t)
    ]
    # Fallback to raw_tokens if stopword removal stripped everything
    tokens = filtered if filtered else raw_tokens
    return " ".join(tokens), tokens


def match_student_filename(filename: str, students: list[dict]) -> dict:
    """Match an uploaded report filename against authorized student records.

    Priority order:
      1. Exact Student ID
      2. Exact Full Name (order-sensitive or token-set equal, unique in scope)
      3. Unique Normalized Name (unique subset/surname/given-name token match)
      4. Suggested Partial-Name Match (requires manual confirmation)
    """
    stem = Path(filename).stem
    norm_stem_raw = unicodedata.normalize("NFC", stem).strip()
    upper_stem = norm_stem_raw.upper()

    # 1. Exact Student ID match
    id_hits = []
    for st in students:
        sid = str(st["id"]).upper()
        if sid and sid in upper_stem:
            id_hits.append(st)
        else:
            # Also match compact STD-0142 if unique
            m = re.search(r"(STD-\d{3,6})", sid)
            if m and m.group(1) in upper_stem:
                id_hits.append(st)
    if len(id_hits) == 1:
        st = id_hits[0]
        return {
            "matchType": "exact_id",
            "status": "Matched",
            "studentId": st["id"],
            "studentName": st["name"],
            "confidence": 1.0,
            "reason": f"Matched by Student ID ({st['id']})",
            "suggestions": [{"id": st["id"], "name": st["name"], "class": st["classLabel"]}],
        }
    if len(id_hits) > 1:
        return {
            "matchType": "ambiguous",
            "status": "Needs Review",
            "studentId": None,
            "studentName": None,
            "confidence": 0.5,
            "reason": "Multiple student IDs detected in filename. Select the correct student.",
            "suggestions": [{"id": s["id"], "name": s["name"], "class": s["classLabel"]} for s in id_hits[:5]],
        }

    norm_stem, stem_tokens = _normalize_text_tokens(stem)
    if not stem_tokens:
        return {
            "matchType": "unmatched",
            "status": "Needs Review",
            "studentId": None,
            "studentName": None,
            "confidence": 0.0,
            "reason": "Filename contains no recognizable student name or ID.",
            "suggestions": [],
        }

    # Precompute normalized student representations
    prepared = []
    for st in students:
        n_en, t_en = _normalize_text_tokens(st["name"])
        n_kh, t_kh = _normalize_text_tokens(st.get("nameKh") or "")
        prepared.append({
            "st": st,
            "norm": n_en,
            "tokens": t_en,
            "token_set": set(t_en),
            "norm_kh": n_kh,
            "tokens_kh": t_kh,
            "token_set_kh": set(t_kh),
        })

    stem_set = set(stem_tokens)

    # 2. Exact Full Name match (exact string or identical token set, e.g. "Chan Sophea" == "Sophea Chan")
    exact_hits = []
    for p in prepared:
        if (norm_stem and (norm_stem == p["norm"] or (p["norm_kh"] and norm_stem == p["norm_kh"]))) or (
            len(stem_tokens) >= 2 and (stem_set == p["token_set"] or (p["token_set_kh"] and stem_set == p["token_set_kh"]))
        ):
            exact_hits.append(p["st"])

    if len(exact_hits) == 1:
        st = exact_hits[0]
        return {
            "matchType": "exact_name",
            "status": "Matched",
            "studentId": st["id"],
            "studentName": st["name"],
            "confidence": 0.98,
            "reason": f"Exact name match ({st['name']})",
            "suggestions": [{"id": st["id"], "name": st["name"], "class": st["classLabel"]}],
        }
    if len(exact_hits) > 1:
        return {
            "matchType": "ambiguous",
            "status": "Needs Review",
            "studentId": None,
            "studentName": None,
            "confidence": 0.6,
            "reason": "Multiple students share this full name. Manual confirmation required.",
            "suggestions": [{"id": s["id"], "name": s["name"], "class": s["classLabel"]} for s in exact_hits[:5]],
        }

    # 3. Unique Normalized Name (e.g. "Oudom.pdf" -> "Seila Oudom", unique token subset)
    token_hits = []
    for p in prepared:
        all_tokens = p["token_set"] | p["token_set_kh"]
        if stem_set.issubset(all_tokens):
            token_hits.append(p["st"])

    if len(token_hits) == 1:
        # Ensure no other student has a near-identical fuzzy token that could cause confusion
        chosen = token_hits[0]
        near_ambiguous = []
        for p in prepared:
            if p["st"]["id"] == chosen["id"]:
                continue
            for st_tok in stem_tokens:
                if len(st_tok) >= 3:
                    for cand_tok in (p["tokens"] + p["tokens_kh"]):
                        if SequenceMatcher(None, st_tok, cand_tok).ratio() >= 0.86:
                            near_ambiguous.append(p["st"])
                            break
        if not near_ambiguous:
            return {
                "matchType": "unique_normalized",
                "status": "Matched",
                "studentId": chosen["id"],
                "studentName": chosen["name"],
                "confidence": 0.9,
                "reason": f"Unique normalized name match ({chosen['name']})",
                "suggestions": [{"id": chosen["id"], "name": chosen["name"], "class": chosen["classLabel"]}],
            }
        # Similar name exists -> require manual confirmation
        candidates = [chosen] + near_ambiguous
        return {
            "matchType": "ambiguous",
            "status": "Needs Review",
            "studentId": None,
            "studentName": None,
            "confidence": 0.65,
            "reason": "Similar student names found in class. Please confirm the student manually.",
            "suggestions": [{"id": s["id"], "name": s["name"], "class": s["classLabel"]} for s in candidates[:5]],
        }

    if len(token_hits) > 1:
        return {
            "matchType": "ambiguous",
            "status": "Needs Review",
            "studentId": None,
            "studentName": None,
            "confidence": 0.6,
            "reason": f"{len(token_hits)} students match \"{norm_stem}\". Manual selection required.",
            "suggestions": [{"id": s["id"], "name": s["name"], "class": s["classLabel"]} for s in token_hits[:5]],
        }

    # 4. Suggested Partial-Name Match (fuzzy / prefix, NEVER auto-assigned)
    scored = []
    for p in prepared:
        best_ratio = SequenceMatcher(None, norm_stem, p["norm"]).ratio()
        if p["norm_kh"]:
            best_ratio = max(best_ratio, SequenceMatcher(None, norm_stem, p["norm_kh"]).ratio())
        # Token-level prefix/similarity check (exact token equality outranks
        # prefix matches so "Seng" ranks above "Sen" for a "Seng" filename token)
        for st_tok in stem_tokens:
            if len(st_tok) < 3:
                continue
            for cand_tok in (p["tokens"] + p["tokens_kh"]):
                if st_tok == cand_tok:
                    best_ratio = max(best_ratio, 0.9)
                elif cand_tok.startswith(st_tok) or st_tok.startswith(cand_tok):
                    best_ratio = max(best_ratio, 0.76)
                else:
                    r = SequenceMatcher(None, st_tok, cand_tok).ratio()
                    if r >= 0.72:
                        best_ratio = max(best_ratio, r)
        if best_ratio >= 0.62:
            scored.append((best_ratio, p["st"]))

    scored.sort(key=lambda x: x[0], reverse=True)
    if scored:
        top = [s for _, s in scored[:4]]
        return {
            "matchType": "partial_suggestion",
            "status": "Needs Review",
            "studentId": None,
            "studentName": None,
            "suggestedStudentId": top[0]["id"],
            "suggestedStudentName": top[0]["name"],
            "confidence": round(scored[0][0], 2),
            "reason": f"Partial match suggested: {top[0]['name']} — confirm student manually.",
            "suggestions": [{"id": s["id"], "name": s["name"], "class": s["classLabel"]} for s in top],
        }

    return {
        "matchType": "unmatched",
        "status": "Needs Review",
        "studentId": None,
        "studentName": None,
        "confidence": 0.0,
        "reason": "No matching student found in the authorized class.",
        "suggestions": [],
    }


def _is_ignored_archive_entry(entry_name: str) -> bool:
    parts = PurePosixPath(entry_name.replace("\\", "/")).parts
    if not parts:
        return True
    if "__MACOSX" in parts:
        return True
    base = parts[-1]
    if base.startswith("._") or base in (".DS_Store", "Thumbs.db", "desktop.ini"):
        return True
    return False


def _is_unsafe_zip_member(info: zipfile.ZipInfo) -> str | None:
    name = info.filename or ""
    if not name:
        return "Empty archive entry name."
    if name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
        return f"Unsafe absolute path in ZIP archive: {name}"
    posix_parts = PurePosixPath(name.replace("\\", "/")).parts
    win_parts = PureWindowsPath(name).parts
    if ".." in posix_parts or ".." in win_parts:
        return f"Path traversal detected in ZIP archive: {name}"
    # Reject symlinks
    mode = (info.external_attr >> 16) & 0o170000
    if mode == 0o120000:
        return f"Symbolic link entry rejected in ZIP archive: {name}"
    return None


def _update_batch(batch_id: str, **fields) -> None:
    with _BATCH_LOCK:
        b = BULK_BATCHES.get(batch_id)
        if not b:
            return
        b.update(fields)
        b["updatedAtTs"] = time.time()


def _is_cancelled(batch_id: str) -> bool:
    with _BATCH_LOCK:
        b = BULK_BATCHES.get(batch_id)
        return bool(not b or b.get("cancelled"))


def _process_bulk_batch(batch_id: str) -> None:
    srv = _srv()
    with _BATCH_LOCK:
        b = BULK_BATCHES.get(batch_id)
        if not b:
            return
        temp_dir = Path(b["tempDir"])
        zip_path = b.get("zipPath")
        raw_files = list(b.get("rawFiles") or [])
        user = b["user"]
        ctx = b["context"]

    try:
        candidates = []  # list of { origName, tempPath, sizeBytes }

        # ── Stage 1: Extracting / collecting documents ──
        if zip_path:
            _update_batch(
                batch_id,
                stage="extracting",
                activity="Inspecting ZIP archive...",
                percent=5,
            )
            try:
                with zipfile.ZipFile(zip_path, "r") as zf:
                    entries = [
                        info for info in zf.infolist()
                        if not info.is_dir() and not _is_ignored_archive_entry(info.filename)
                    ]
                    if len(entries) > MAX_FILES_PER_BATCH:
                        raise ValueError(
                            f"Archive contains {len(entries)} files, exceeding the batch limit of {MAX_FILES_PER_BATCH} files."
                        )
                    if not entries:
                        raise ValueError("ZIP archive contains no document files.")

                    total_entries = len(entries)
                    running_uncompressed = 0
                    _update_batch(
                        batch_id,
                        totalFiles=total_entries,
                        processedFiles=0,
                        activity=f"Extracting {total_entries} report file{'s' if total_entries != 1 else ''}...",
                    )

                    for idx, info in enumerate(entries, start=1):
                        if _is_cancelled(batch_id):
                            shutil.rmtree(temp_dir, ignore_errors=True)
                            return

                        unsafe_err = _is_unsafe_zip_member(info)
                        if unsafe_err:
                            raise ValueError(unsafe_err)

                        if info.file_size > MAX_SINGLE_FILE_BYTES:
                            orig_name = os.path.basename(info.filename.replace("\\", "/")) or f"entry_{idx}"
                            candidates.append({
                                "origName": orig_name,
                                "tempPath": None,
                                "sizeBytes": info.file_size,
                                "preError": f"File exceeds the {MAX_SINGLE_FILE_BYTES // (1024 * 1024)} MB limit.",
                            })
                            continue

                        if info.compress_size > 1024 and (info.file_size / info.compress_size) > MAX_ZIP_COMPRESSION_RATIO:
                            raise ValueError("Suspicious compression ratio detected (possible ZIP decompression bomb).")

                        orig_name = os.path.basename(info.filename.replace("\\", "/"))
                        safe_stem = re.sub(r"[^a-zA-Z0-9_.\-]", "_", orig_name)
                        out_name = f"{uuid.uuid4().hex[:8]}_{safe_stem}"
                        out_path = temp_dir / out_name

                        extracted_bytes = 0
                        with zf.open(info, "r") as src, open(out_path, "wb") as dst:
                            while True:
                                chunk = src.read(65536)
                                if not chunk:
                                    break
                                extracted_bytes += len(chunk)
                                running_uncompressed += len(chunk)
                                if extracted_bytes > MAX_SINGLE_FILE_BYTES:
                                    raise ValueError(f"'{orig_name}' exceeded 15 MB during extraction.")
                                if running_uncompressed > MAX_TOTAL_UNCOMPRESSED_BYTES:
                                    raise ValueError("Archive uncompressed size exceeds 250 MB safety limit.")
                                dst.write(chunk)

                        candidates.append({
                            "origName": orig_name,
                            "tempPath": str(out_path),
                            "sizeBytes": extracted_bytes,
                            "preError": None,
                        })
                        pct = 5 + int((idx / total_entries) * 25)
                        _update_batch(
                            batch_id,
                            processedFiles=idx,
                            percent=pct,
                            activity=f"Extracting {idx} of {total_entries} report files...",
                        )
            except zipfile.BadZipFile:
                raise ValueError("The uploaded file is not a valid or uncorrupted ZIP archive.")
            finally:
                try:
                    if zip_path and os.path.exists(zip_path):
                        os.remove(zip_path)
                except Exception:
                    pass
        else:
            candidates = raw_files
            _update_batch(
                batch_id,
                totalFiles=len(candidates),
                processedFiles=len(candidates),
                percent=30,
                activity=f"Collected {len(candidates)} uploaded file{'s' if len(candidates) != 1 else ''}...",
            )

        if _is_cancelled(batch_id):
            shutil.rmtree(temp_dir, ignore_errors=True)
            return

        total = len(candidates)
        if total == 0:
            raise ValueError("No supported report documents were detected.")

        with _BATCH_LOCK:
            b = BULK_BATCHES.get(batch_id)
            if b:
                if "extracting" not in b["completedStages"]:
                    b["completedStages"].append("extracting")

        # ── Stage 2: Validating document formats ──
        _update_batch(
            batch_id,
            stage="validating",
            totalFiles=total,
            processedFiles=0,
            percent=32,
            activity=f"Validating {total} report document{'s' if total != 1 else ''}...",
        )

        validated = []
        for idx, cand in enumerate(candidates, start=1):
            if _is_cancelled(batch_id):
                shutil.rmtree(temp_dir, ignore_errors=True)
                return

            orig_name = cand["origName"]
            ext = orig_name.rsplit(".", 1)[-1].lower() if "." in orig_name else ""
            temp_path = cand.get("tempPath")
            pre_error = cand.get("preError")
            size_bytes = cand.get("sizeBytes") or 0

            valid = True
            error_msg = None

            if pre_error:
                valid = False
                error_msg = pre_error
            elif ext not in ALLOWED_REPORT_EXTS:
                valid = False
                error_msg = f"Unsupported format .{ext or 'unknown'}. Only PDF, PNG, JPG, and WEBP are accepted."
            elif size_bytes > MAX_SINGLE_FILE_BYTES:
                valid = False
                error_msg = f"File size exceeds {MAX_SINGLE_FILE_BYTES // (1024 * 1024)} MB limit."
            elif not temp_path or not os.path.isfile(temp_path):
                valid = False
                error_msg = "Extracted document could not be read."
            else:
                with open(temp_path, "rb") as fh:
                    header_bytes = fh.read(64)
                ok_sig, sig_err = srv._validate_report_magic_bytes(ext, header_bytes)
                if not ok_sig:
                    valid = False
                    error_msg = sig_err

            validated.append({
                "itemId": f"item_{uuid.uuid4().hex[:10]}",
                "fileName": orig_name,
                "ext": ext,
                "tempPath": temp_path,
                "sizeBytes": size_bytes,
                "fileSize": srv._format_bytes(size_bytes),
                "valid": valid,
                "error": error_msg,
            })
            pct = 32 + int((idx / total) * 28)
            _update_batch(
                batch_id,
                processedFiles=idx,
                percent=pct,
                activity=f"Validating document {idx} of {total}: {orig_name}",
            )

        with _BATCH_LOCK:
            b = BULK_BATCHES.get(batch_id)
            if b and "validating" not in b["completedStages"]:
                b["completedStages"].append("validating")

        # Real validated count for the wizard's processing checklist
        _update_batch(batch_id, validFiles=sum(1 for v in validated if v["valid"]))

        # ── Stage 3: Retrieving authorized students & matching ──
        _update_batch(
            batch_id,
            stage="matching",
            processedFiles=0,
            percent=62,
            activity="Matching student names...",
        )

        students = _authorized_students_for_scope(user, ctx["classGrade"])
        existing_transcripts = srv.load_transcripts()

        # Index existing reports for this exact slot
        existing_by_student = {}
        for tr in existing_transcripts:
            if (
                tr.get("department") == ctx["department"]
                and tr.get("category") == ctx["category"]
                and tr.get("reportingPeriod") == ctx["reportingPeriod"]
                and tr.get("academicYear") == ctx["academicYear"]
            ):
                existing_by_student[str(tr.get("studentId"))] = {
                    "id": tr.get("id"),
                    "fileName": tr.get("fileName"),
                    "workflow": tr.get("workflow"),
                    "status": tr.get("status"),
                    "verified": bool(tr.get("verified")),
                    "uploadedAt": tr.get("uploadedAt"),
                }

        items = []
        matched_student_counts: dict[str, int] = {}

        for idx, v in enumerate(validated, start=1):
            if _is_cancelled(batch_id):
                shutil.rmtree(temp_dir, ignore_errors=True)
                return

            if not v["valid"]:
                items.append({
                    **v,
                    "rowNum": idx,
                    "matchType": "invalid_file",
                    "status": "Invalid File",
                    "studentId": None,
                    "studentName": None,
                    "suggestedStudentId": None,
                    "suggestions": [],
                    "reason": v["error"],
                    "hasExistingReport": False,
                    "existingReport": None,
                    "batchDuplicate": False,
                    "duplicatePolicy": "skip",
                    "included": False,
                })
            else:
                m = match_student_filename(v["fileName"], students)
                sid = m.get("studentId")
                if sid:
                    matched_student_counts[sid] = matched_student_counts.get(sid, 0) + 1
                existing = existing_by_student.get(str(sid)) if sid else None
                status = m["status"]
                if existing and status == "Matched":
                    status = "Duplicate"

                items.append({
                    **v,
                    "rowNum": idx,
                    "matchType": m["matchType"],
                    "status": status,
                    "studentId": sid,
                    "studentName": m.get("studentName"),
                    "suggestedStudentId": m.get("suggestedStudentId"),
                    "suggestions": m.get("suggestions") or [],
                    "confidence": m.get("confidence", 0.0),
                    "reason": m.get("reason") or "",
                    "hasExistingReport": bool(existing),
                    "existingReport": existing,
                    "batchDuplicate": False,
                    "duplicatePolicy": "keep_existing" if existing else "replace",
                    "included": True,
                })

            pct = 62 + int((idx / total) * 28)
            _update_batch(
                batch_id,
                processedFiles=idx,
                percent=pct,
                activity=f"Matching student {idx} of {total}: {v['fileName']}",
            )

        with _BATCH_LOCK:
            b = BULK_BATCHES.get(batch_id)
            if b and "matching" not in b["completedStages"]:
                b["completedStages"].append("matching")

        # Real matched count for the wizard's processing checklist
        _update_batch(
            batch_id,
            matchedFiles=sum(1 for it in items if it.get("studentId")),
        )

        # ── Stage 4: Detecting intra-batch duplicates & preparing verification ──
        _update_batch(
            batch_id,
            stage="preparing",
            percent=92,
            activity="Preparing report verification...",
        )

        for item in items:
            sid = item.get("studentId")
            if sid and matched_student_counts.get(sid, 0) > 1:
                item["batchDuplicate"] = True
                item["status"] = "Duplicate"
                item["reason"] = "Multiple uploaded files matched this same student. Resolve the conflict before submitting."

        matched_count = sum(1 for it in items if it["status"] == "Matched")
        needs_review_count = sum(1 for it in items if it["status"] in ("Needs Review", "Duplicate", "Unmatched"))
        invalid_count = sum(1 for it in items if it["status"] == "Invalid File")

        with _BATCH_LOCK:
            b = BULK_BATCHES.get(batch_id)
            if not b or b.get("cancelled"):
                shutil.rmtree(temp_dir, ignore_errors=True)
                return
            if "preparing" not in b["completedStages"]:
                b["completedStages"].append("preparing")
            b["items"] = items
            b["students"] = students
            b["existingByStudent"] = existing_by_student
            b["status"] = "ready"
            b["stage"] = "ready"
            b["percent"] = 100
            b["processedFiles"] = total
            b["activity"] = f"Prepared {total} report{'s' if total != 1 else ''} for verification."
            b["summary"] = {
                "total": total,
                "matched": matched_count,
                "needsReview": needs_review_count,
                "invalid": invalid_count,
            }
            b["updatedAtTs"] = time.time()

        try:
            srv.ACADEMIC.audit(
                user.get("id") or "TCH-2024-042",
                user.get("role") or "teacher",
                "BULK_REPORT_BATCH_PROCESSED",
                "transcript_batch",
                batch_id,
                f"Processed {total} bulk report files for {ctx['classGrade']} ({ctx['reportingPeriod']})",
                {"total": total, "matched": matched_count, "needsReview": needs_review_count, "invalid": invalid_count},
            )
        except Exception:
            pass

    except Exception as exc:
        with _BATCH_LOCK:
            b = BULK_BATCHES.get(batch_id)
            if b:
                b["status"] = "error"
                b["stage"] = "error"
                b["error"] = str(exc)
                b["activity"] = str(exc)
                b["updatedAtTs"] = time.time()
        shutil.rmtree(temp_dir, ignore_errors=True)


@bulk_reports_bp.route("/api/academic/transcripts/bulk/context", methods=["GET"])
def bulk_context():
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    if user.get("role") not in ("teacher", "admin", "principal", "superadmin"):
        return jsonify({"error": {"code": "FORBIDDEN", "message": "Only teachers and administrators may upload reports"}}), 403

    class_grade = (request.args.get("classGrade") or "10A").strip()
    if user.get("role") == "teacher" and not srv._teacher_can_class(user, class_grade):
        return jsonify({"error": {"code": "FORBIDDEN", "message": f"You are not assigned to class {class_grade}."}}), 403

    dept = srv._normalize_department(request.args.get("department") or "english")
    if dept == "all":
        dept = "english"
    term = (request.args.get("term") or "Semester 1").strip()
    reporting_period = (request.args.get("reportingPeriod") or term).strip()
    academic_year = (request.args.get("academicYear") or "2025–2026").strip()
    category = srv._normalize_category(request.args.get("category"), reporting_period)

    students = _authorized_students_for_scope(user, class_grade)
    transcripts = srv.load_transcripts()
    existing_map = {}
    for tr in transcripts:
        if (
            tr.get("department") == dept
            and tr.get("category") == category
            and tr.get("reportingPeriod") == reporting_period
            and tr.get("academicYear") == academic_year
        ):
            existing_map[str(tr.get("studentId"))] = {
                "id": tr.get("id"),
                "fileName": tr.get("fileName"),
                "fileSize": tr.get("fileSize"),
                "workflow": tr.get("workflow"),
                "status": tr.get("status"),
                "verified": bool(tr.get("verified")),
                "uploadedAt": tr.get("uploadedAt"),
                "publishedAt": tr.get("publishedAt"),
                "decisionNote": tr.get("decisionNote") or "",
            }

    return jsonify({
        "success": True,
        "context": {
            "classGrade": class_grade,
            "classCode": _normalize_class_code(class_grade),
            "department": dept,
            "departmentLabel": srv._DEPT_META.get(dept, {}).get("label", "English Language"),
            "term": term,
            "reportingPeriod": reporting_period,
            "academicYear": academic_year,
            "category": category,
        },
        "authorizedClasses": _authorized_classes_for_user(user),
        "students": students,
        "existingByStudent": existing_map,
    })


@bulk_reports_bp.route("/api/academic/transcripts/bulk/upload", methods=["POST"])
def bulk_upload_start():
    _cleanup_expired_batches()
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required to upload academic reports"}}), 401
    if user.get("role") not in ("teacher", "admin", "principal", "superadmin"):
        return jsonify({"error": {"code": "FORBIDDEN", "message": "Only teachers and administrators may upload bulk academic reports"}}), 403

    class_grade = (request.form.get("classGrade") or "Grade 10A").strip()
    if user.get("role") == "teacher" and not srv._teacher_can_class(user, class_grade):
        return jsonify({"error": {"code": "FORBIDDEN", "message": f"You are not authorized to upload reports for {class_grade}."}}), 403

    dept_key = srv._normalize_department(request.form.get("department") or "english")
    if dept_key == "all":
        dept_key = "english"
    dept_label = srv._DEPT_META.get(dept_key, {}).get("label") or request.form.get("departmentLabel") or "English Language"
    term = (request.form.get("term") or "Semester 1").strip()
    reporting_period = (request.form.get("reportingPeriod") or term).strip()
    academic_year = (request.form.get("academicYear") or "2025–2026").strip()
    category = srv._normalize_category(request.form.get("category"), reporting_period)

    zip_file = request.files.get("zipFile")
    uploaded_files = request.files.getlist("files")
    if (not zip_file or not zip_file.filename) and not uploaded_files:
        return jsonify({"error": {"code": "MISSING_FILES", "message": "Select a ZIP archive or folder containing student reports."}}), 400

    batch_id = f"bulk_{uuid.uuid4().hex[:12]}"
    batch_dir = TMP_BULK_DIR / batch_id
    batch_dir.mkdir(parents=True, exist_ok=True)

    zip_path = None
    raw_files = []

    try:
        if zip_file and zip_file.filename:
            orig_zip = os.path.basename(zip_file.filename)
            if not orig_zip.lower().endswith(".zip"):
                shutil.rmtree(batch_dir, ignore_errors=True)
                return jsonify({"error": {"code": "INVALID_ARCHIVE", "message": "Selected archive must be a .zip file."}}), 400
            zip_path = str(batch_dir / f"upload_{uuid.uuid4().hex[:6]}.zip")
            zip_file.save(zip_path)
            if os.path.getsize(zip_path) == 0:
                shutil.rmtree(batch_dir, ignore_errors=True)
                return jsonify({"error": {"code": "EMPTY_ARCHIVE", "message": "The uploaded ZIP archive is empty."}}), 400
        else:
            filtered_files = [
                f for f in uploaded_files
                if f and f.filename and not _is_ignored_archive_entry(f.filename)
            ]
            if len(filtered_files) > MAX_FILES_PER_BATCH:
                shutil.rmtree(batch_dir, ignore_errors=True)
                return jsonify({"error": {"code": "TOO_MANY_FILES", "message": f"Batch exceeds the {MAX_FILES_PER_BATCH} file limit."}}), 400
            if not filtered_files:
                shutil.rmtree(batch_dir, ignore_errors=True)
                return jsonify({"error": {"code": "EMPTY_FOLDER", "message": "No valid files were found in the selected folder."}}), 400
            for idx, f in enumerate(filtered_files, start=1):
                orig_name = os.path.basename(f.filename.replace("\\", "/"))
                safe_stem = re.sub(r"[^a-zA-Z0-9_.\-]", "_", orig_name)
                safe_name = f"{uuid.uuid4().hex[:8]}_{safe_stem}"
                dst_path = batch_dir / safe_name
                f.save(str(dst_path))
                raw_files.append({
                    "origName": orig_name,
                    "tempPath": str(dst_path),
                    "sizeBytes": os.path.getsize(dst_path),
                    "preError": None,
                })
    except Exception as exc:
        shutil.rmtree(batch_dir, ignore_errors=True)
        return jsonify({"error": {"code": "UPLOAD_ERROR", "message": str(exc)}}), 400

    now_ts = time.time()
    with _BATCH_LOCK:
        BULK_BATCHES[batch_id] = {
            "batchId": batch_id,
            "user": user,
            "ownerId": user.get("id"),
            "tempDir": str(batch_dir),
            "zipPath": zip_path,
            "rawFiles": raw_files,
            "context": {
                "classGrade": class_grade,
                "department": dept_key,
                "departmentLabel": dept_label,
                "term": term,
                "reportingPeriod": reporting_period,
                "academicYear": academic_year,
                "category": category,
                "campus": user.get("campus") or "Sen Sok",
            },
            "status": "processing",
            "stage": "extracting" if zip_path else "validating",
            "completedStages": [],
            "percent": 2,
            "processedFiles": 0,
            "totalFiles": len(raw_files),
            "activity": "Starting bulk report processing...",
            "error": None,
            "cancelled": False,
            "items": [],
            "students": [],
            "existingByStudent": {},
            "summary": None,
            "createdAtTs": now_ts,
            "updatedAtTs": now_ts,
        }

    sync_mode = (request.args.get("sync") or "").strip().lower() in ("1", "true", "yes")
    if sync_mode:
        _process_bulk_batch(batch_id)
    else:
        t = threading.Thread(target=_process_bulk_batch, args=(batch_id,), daemon=True)
        t.start()

    with _BATCH_LOCK:
        b = BULK_BATCHES.get(batch_id, {})
        payload = _serialize_batch_status(b)

    return jsonify({"success": True, **payload}), 202 if not sync_mode else 200


def _serialize_batch_status(b: dict) -> dict:
    elapsed_ms = int((time.time() - b.get("createdAtTs", time.time())) * 1000)
    data = {
        "batchId": b.get("batchId"),
        "status": b.get("status"),
        "stage": b.get("stage"),
        "completedStages": list(b.get("completedStages") or []),
        "percent": int(b.get("percent") or 0),
        "processedFiles": int(b.get("processedFiles") or 0),
        "totalFiles": int(b.get("totalFiles") or 0),
        "validFiles": b.get("validFiles"),
        "matchedFiles": b.get("matchedFiles"),
        "activity": b.get("activity") or "",
        "elapsedMs": elapsed_ms,
        "cancelled": bool(b.get("cancelled")),
        "error": b.get("error"),
        "context": b.get("context"),
    }
    if b.get("status") == "ready":
        data["summary"] = b.get("summary")
        data["students"] = b.get("students")
        data["existingByStudent"] = b.get("existingByStudent")
        data["items"] = [
            {k: v for k, v in it.items() if k != "tempPath"}
            for it in (b.get("items") or [])
        ]
    return data


def _authorize_batch_owner(batch_id: str, user: dict) -> tuple[dict | None, tuple | None]:
    with _BATCH_LOCK:
        b = BULK_BATCHES.get(batch_id)
    if not b:
        return None, (jsonify({"error": {"code": "NOT_FOUND", "message": "Bulk upload batch was not found or has expired."}}), 404)
    role = (user.get("role") or "").lower()
    if role == "teacher" and b.get("ownerId") != user.get("id"):
        return None, (jsonify({"error": {"code": "FORBIDDEN", "message": "You may only access your own bulk upload batch."}}), 403)
    return b, None


@bulk_reports_bp.route("/api/academic/transcripts/bulk/<batch_id>/status", methods=["GET"])
def bulk_status(batch_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    b, err = _authorize_batch_owner(batch_id, user)
    if err:
        return err
    with _BATCH_LOCK:
        payload = _serialize_batch_status(BULK_BATCHES.get(batch_id, b))
    return jsonify({"success": True, **payload})


@bulk_reports_bp.route("/api/academic/transcripts/bulk/<batch_id>/cancel", methods=["POST"])
def bulk_cancel(batch_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    b, err = _authorize_batch_owner(batch_id, user)
    if err:
        return err
    with _BATCH_LOCK:
        cur = BULK_BATCHES.get(batch_id)
        if cur:
            cur["cancelled"] = True
            cur["status"] = "cancelled"
            cur["activity"] = "Cancelled by teacher."
            temp_dir = cur.get("tempDir")
            if temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)
            BULK_BATCHES.pop(batch_id, None)
    return jsonify({"success": True, "message": "Bulk upload cancelled and temporary files removed."})


@bulk_reports_bp.route("/api/academic/transcripts/bulk/<batch_id>/preview/<item_id>", methods=["GET"])
def bulk_preview_item(batch_id: str, item_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    b, err = _authorize_batch_owner(batch_id, user)
    if err:
        return err

    with _BATCH_LOCK:
        cur = BULK_BATCHES.get(batch_id) or {}
        item = next((it for it in cur.get("items", []) if it.get("itemId") == item_id), None)
        temp_dir = cur.get("tempDir") or ""

    if not item or not item.get("valid") or not item.get("tempPath"):
        return jsonify({"error": {"code": "NOT_FOUND", "message": "Document preview unavailable."}}), 404

    real_base = os.path.realpath(temp_dir)
    real_file = os.path.realpath(item["tempPath"])
    if not real_file.startswith(real_base) or not os.path.isfile(real_file):
        return jsonify({"error": {"code": "FILE_NOT_FOUND", "message": "Temporary document no longer exists."}}), 404

    ext = (item.get("ext") or "pdf").lower()
    mime = "application/pdf" if ext == "pdf" else f"image/{'jpeg' if ext == 'jpg' else ext}"
    resp = send_file(real_file, mimetype=mime, as_attachment=False, download_name=item.get("fileName"))
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "private, no-store, max-age=0"
    return resp


@bulk_reports_bp.route("/api/academic/transcripts/bulk/<batch_id>/item/<item_id>/replace", methods=["POST"])
def bulk_replace_item(batch_id: str, item_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    b, err = _authorize_batch_owner(batch_id, user)
    if err:
        return err

    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": {"code": "MISSING_FILE", "message": "Select a replacement file."}}), 400

    orig_name = os.path.basename(file.filename.replace("\\", "/"))
    ext = orig_name.rsplit(".", 1)[-1].lower() if "." in orig_name else ""
    file_bytes = file.read()
    size_bytes = len(file_bytes)

    if ext not in ALLOWED_REPORT_EXTS:
        return jsonify({"error": {"code": "INVALID_FILE_TYPE", "message": f"Unsupported format .{ext or 'unknown'}."}}), 400
    if size_bytes > MAX_SINGLE_FILE_BYTES:
        return jsonify({"error": {"code": "FILE_TOO_LARGE", "message": "Replacement file exceeds 15 MB limit."}}), 400
    ok_sig, sig_err = srv._validate_report_magic_bytes(ext, file_bytes[:64])
    if not ok_sig:
        return jsonify({"error": {"code": "INVALID_FILE_SIGNATURE", "message": sig_err}}), 400

    with _BATCH_LOCK:
        cur = BULK_BATCHES.get(batch_id)
        if not cur:
            return jsonify({"error": {"code": "NOT_FOUND", "message": "Batch expired."}}), 404
        item = next((it for it in cur.get("items", []) if it.get("itemId") == item_id), None)
        if not item:
            return jsonify({"error": {"code": "NOT_FOUND", "message": "Batch item not found."}}), 404
        old_path = item.get("tempPath")
        if old_path and os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except Exception:
                pass
        safe_stem = re.sub(r"[^a-zA-Z0-9_.\-]", "_", orig_name)
        safe_name = f"{uuid.uuid4().hex[:8]}_{safe_stem}"
        new_path = Path(cur["tempDir"]) / safe_name
        new_path.write_bytes(file_bytes)
        item.update({
            "fileName": orig_name,
            "ext": ext,
            "tempPath": str(new_path),
            "sizeBytes": size_bytes,
            "fileSize": srv._format_bytes(size_bytes),
            "valid": True,
            "error": None,
            "included": True,
        })
        if not item.get("studentId"):
            m = match_student_filename(orig_name, cur.get("students") or [])
            item["matchType"] = m["matchType"]
            item["status"] = m["status"]
            item["studentId"] = m.get("studentId")
            item["studentName"] = m.get("studentName")
            item["suggestions"] = m.get("suggestions") or []
            item["reason"] = m.get("reason") or ""
        else:
            item["status"] = "Duplicate" if item.get("hasExistingReport") else "Matched"
            item["reason"] = "Replacement file uploaded."
        sanitized = {k: v for k, v in item.items() if k != "tempPath"}

    return jsonify({"success": True, "item": sanitized})


def _execute_bulk_submit(submission_id: str, batch_id: str, user: dict, decisions: list[dict]) -> None:
    srv = _srv()
    with _BATCH_LOCK:
        b = BULK_BATCHES.get(batch_id)
        sub = BULK_SUBMISSIONS.get(submission_id)
        if not b or not sub:
            return
        ctx = b["context"]
        items_by_id = {it["itemId"]: it for it in b.get("items", [])}
        authorized_students = {st["id"]: st for st in (b.get("students") or [])}

    transcripts = srv.load_transcripts()
    uploader_name = user.get("name") or "Teacher"
    created_records = []
    replaced_records = []
    stored_filenames = []
    results = []
    saved_count = 0
    skipped_count = 0
    failed_count = 0

    total_ops = len(decisions)
    for idx, dec in enumerate(decisions, start=1):
        item_id = dec.get("itemId")
        action = (dec.get("action") or "include").lower()
        student_id = (dec.get("studentId") or "").strip()
        dup_policy = (dec.get("duplicatePolicy") or "keep_existing").lower()
        item = items_by_id.get(item_id)

        if not item:
            failed_count += 1
            results.append({"itemId": item_id, "status": "failed", "error": "Item not found in batch."})
            continue

        if action == "skip" or not item.get("valid"):
            skipped_count += 1
            results.append({"itemId": item_id, "fileName": item["fileName"], "status": "skipped", "reason": "Excluded by teacher or invalid document."})
            with _BATCH_LOCK:
                sub["processedCount"] = idx
                sub["skippedCount"] = skipped_count
                sub["percent"] = int((idx / max(total_ops, 1)) * 100)
                sub["activity"] = f"Processing {idx} of {total_ops} reports..."
            continue

        if not student_id or student_id not in authorized_students:
            failed_count += 1
            results.append({
                "itemId": item_id,
                "fileName": item["fileName"],
                "studentId": student_id,
                "status": "failed",
                "error": "Assigned student is missing or outside your authorized class.",
            })
            continue

        st_obj = authorized_students[student_id]
        existing = next(
            (
                t for t in transcripts
                if str(t.get("studentId")) == student_id
                and t.get("department") == ctx["department"]
                and t.get("category") == ctx["category"]
                and t.get("reportingPeriod") == ctx["reportingPeriod"]
                and t.get("academicYear") == ctx["academicYear"]
            ),
            None,
        )

        if existing and dup_policy in ("keep_existing", "skip"):
            skipped_count += 1
            results.append({
                "itemId": item_id,
                "fileName": item["fileName"],
                "studentId": student_id,
                "studentName": st_obj["name"],
                "status": "skipped",
                "reason": "Kept existing report.",
            })
            with _BATCH_LOCK:
                sub["processedCount"] = idx
                sub["skippedCount"] = skipped_count
                sub["percent"] = int((idx / max(total_ops, 1)) * 100)
                sub["activity"] = f"Skipped existing report for {st_obj['name']}..."
            continue

        temp_path = item.get("tempPath")
        if not temp_path or not os.path.isfile(temp_path):
            failed_count += 1
            results.append({
                "itemId": item_id,
                "fileName": item["fileName"],
                "studentId": student_id,
                "studentName": st_obj["name"],
                "status": "failed",
                "error": "Temporary file missing; retry or re-select file.",
            })
            continue

        try:
            with open(temp_path, "rb") as fh:
                file_bytes = fh.read()
            ext = item["ext"]
            ok_sig, sig_err = srv._validate_report_magic_bytes(ext, file_bytes[:64])
            if not ok_sig:
                raise ValueError(sig_err or "Invalid document signature.")

            ts = int(datetime.now().timestamp())
            clean_sid = re.sub(r"[^a-zA-Z0-9_\-]", "", student_id)
            clean_base = re.sub(r"[^a-zA-Z0-9_\-.]", "_", item["fileName"])
            if not clean_base.lower().endswith(f".{ext}"):
                clean_base = f"report.{ext}"
            stored_filename = f"tr_{ts}_{clean_sid}_{uuid.uuid4().hex[:4]}_{clean_base}"
            stored_path = os.path.join(srv.TRANSCRIPTS_UPLOAD_DIR, stored_filename)
            with open(stored_path, "wb") as out_fh:
                out_fh.write(file_bytes)

            new_id = f"tr_{ts}_{uuid.uuid4().hex[:6]}"
            now_iso = datetime.now().isoformat()
            mime = "application/pdf" if ext == "pdf" else f"image/{'jpeg' if ext == 'jpg' else ext}"
            # Teachers NEVER bypass Principal approval: always pending_approval
            record = srv._normalize_transcript_record({
                "id": new_id,
                "studentId": student_id,
                "studentName": st_obj["name"],
                "classGrade": st_obj["classLabel"],
                "department": ctx["department"],
                "departmentLabel": ctx["departmentLabel"],
                "category": ctx["category"],
                "title": f"{st_obj['classLabel']} {ctx['reportingPeriod']} Official Report",
                "reportingPeriod": ctx["reportingPeriod"],
                "academicYear": ctx["academicYear"],
                "campus": st_obj["campus"],
                "term": f"{ctx['reportingPeriod']} ({ctx['academicYear']})",
                "fileName": item["fileName"],
                "storedFileName": stored_filename,
                "fileType": mime,
                "fileSize": item["fileSize"],
                "fileSizeBytes": len(file_bytes),
                "uploadedBy": uploader_name,
                "uploadedById": user.get("id"),
                "uploadedByRole": user.get("role", "teacher"),
                "uploadedAt": now_iso,
                "publishedAt": None,
                "workflow": "pending_approval",
                "status": "Pending Principal Approval",
                "verified": False,
                "notes": f"Bulk upload batch {batch_id}",
            })

            if existing:
                replaced_records.append(existing)
                transcripts = [t for t in transcripts if t.get("id") != existing.get("id")]
            transcripts.insert(0, record)
            created_records.append(record)
            stored_filenames.append(stored_filename)
            saved_count += 1

            # Audit individual report upload + match provenance
            try:
                srv.ACADEMIC.audit(
                    user.get("id") or "TCH-2024-042",
                    user.get("role") or "teacher",
                    "ACADEMIC_REPORT_UPLOADED",
                    "transcript",
                    new_id,
                    f"Bulk uploaded {ctx['category']} report ({ctx['departmentLabel']}) for {student_id} [pending_approval]",
                    {
                        "studentId": student_id,
                        "batchId": batch_id,
                        "matchType": item.get("matchType"),
                        "correctedByTeacher": bool(dec.get("manuallyCorrected")),
                        "replacedTranscriptId": existing.get("id") if existing else None,
                    },
                )
            except Exception:
                pass

            # Remove temp file for succeeded item
            try:
                os.remove(temp_path)
            except Exception:
                pass

            results.append({
                "itemId": item_id,
                "fileName": item["fileName"],
                "studentId": student_id,
                "studentName": st_obj["name"],
                "transcriptId": new_id,
                "status": "submitted",
            })
        except Exception as exc:
            failed_count += 1
            results.append({
                "itemId": item_id,
                "fileName": item["fileName"],
                "studentId": student_id,
                "studentName": st_obj["name"],
                "status": "failed",
                "error": str(exc),
            })

        with _BATCH_LOCK:
            sub["processedCount"] = idx
            sub["savedCount"] = saved_count
            sub["skippedCount"] = skipped_count
            sub["failedCount"] = failed_count
            sub["percent"] = int((idx / max(total_ops, 1)) * 100)
            sub["activity"] = f"Submitting reports... {saved_count} of {total_ops} processed."

    if created_records:
        srv.save_transcripts(transcripts)

    undo_id = f"bundo_{uuid.uuid4().hex[:10]}" if created_records else None
    if undo_id:
        with _BATCH_LOCK:
            BULK_UNDO_LEDGER[undo_id] = {
                "createdIds": [r["id"] for r in created_records],
                "replaced": replaced_records,
                "storedFileNames": stored_filenames,
                "createdAt": time.time(),
                "uploaderId": user.get("id"),
                "uploaderRole": user.get("role"),
            }

    try:
        srv.ACADEMIC.audit(
            user.get("id") or "TCH-2024-042",
            user.get("role") or "teacher",
            "BULK_REPORT_BATCH_SUBMITTED",
            "transcript_batch",
            batch_id,
            f"Submitted {saved_count} report(s), skipped {skipped_count}, failed {failed_count}",
            {"saved": saved_count, "skipped": skipped_count, "failed": failed_count, "undoId": undo_id},
        )
    except Exception:
        pass

    # Clean up batch temp directory if nothing failed
    if failed_count == 0:
        with _BATCH_LOCK:
            b_done = BULK_BATCHES.pop(batch_id, None)
            if b_done and b_done.get("tempDir"):
                shutil.rmtree(b_done["tempDir"], ignore_errors=True)

    with _BATCH_LOCK:
        sub["status"] = "completed"
        sub["percent"] = 100
        sub["savedCount"] = saved_count
        sub["skippedCount"] = skipped_count
        sub["failedCount"] = failed_count
        sub["results"] = results
        sub["undoId"] = undo_id
        sub["activity"] = f"{saved_count} report{'s' if saved_count != 1 else ''} submitted for Principal approval."


@bulk_reports_bp.route("/api/academic/transcripts/bulk/<batch_id>/submit", methods=["POST"])
def bulk_submit(batch_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    if user.get("role") not in ("teacher", "admin", "principal", "superadmin"):
        return jsonify({"error": {"code": "FORBIDDEN", "message": "Only teachers and administrators may submit reports"}}), 403

    b, err = _authorize_batch_owner(batch_id, user)
    if err:
        return err

    payload = request.get_json(silent=True) or {}
    decisions = payload.get("items") or []
    if not isinstance(decisions, list) or not decisions:
        return jsonify({"error": {"code": "EMPTY_SUBMISSION", "message": "No report items provided for submission."}}), 400

    with _BATCH_LOCK:
        cur = BULK_BATCHES.get(batch_id)
        if not cur or cur.get("status") != "ready":
            return jsonify({"error": {"code": "BATCH_NOT_READY", "message": "Batch is still processing or unavailable."}}), 409
        items_by_id = {it["itemId"]: it for it in cur.get("items", [])}
        authorized_ids = {st["id"] for st in (cur.get("students") or [])}
        existing_by_student = cur.get("existingByStudent") or {}

    # Server-side pre-flight validation before accepting submission
    seen_students: dict[str, str] = {}
    for dec in decisions:
        action = (dec.get("action") or "include").lower()
        if action == "skip":
            continue
        item = items_by_id.get(dec.get("itemId"))
        if not item:
            return jsonify({"error": {"code": "INVALID_ITEM", "message": "One or more items were not found in this batch."}}), 400
        if not item.get("valid"):
            return jsonify({"error": {"code": "INVALID_FILE", "message": f"'{item['fileName']}' is invalid and must be excluded or replaced before submitting."}}), 400
        sid = (dec.get("studentId") or "").strip()
        if not sid:
            return jsonify({"error": {"code": "UNASSIGNED_REPORT", "message": f"Assign a student to '{item['fileName']}' or exclude it before submitting."}}), 400
        if sid not in authorized_ids:
            return jsonify({"error": {"code": "UNAUTHORIZED_STUDENT", "message": f"Student {sid} is outside your authorized class scope."}}), 403
        dup_policy = (dec.get("duplicatePolicy") or ("keep_existing" if sid in existing_by_student else "replace")).lower()
        if dup_policy not in ("keep_existing", "replace", "skip"):
            return jsonify({"error": {"code": "INVALID_POLICY", "message": "Invalid duplicate handling option."}}), 400
        if dup_policy in ("keep_existing", "skip") and sid in existing_by_student:
            continue
        if sid in seen_students:
            return jsonify({
                "error": {
                    "code": "DUPLICATE_BATCH_STUDENT",
                    "message": f"Multiple files are assigned to student {sid} ('{seen_students[sid]}' and '{item['fileName']}'). Resolve conflicts before submitting.",
                }
            }), 409
        seen_students[sid] = item["fileName"]

    submission_id = f"bsub_{uuid.uuid4().hex[:12]}"
    with _BATCH_LOCK:
        BULK_SUBMISSIONS[submission_id] = {
            "submissionId": submission_id,
            "batchId": batch_id,
            "ownerId": user.get("id"),
            "status": "submitting",
            "percent": 0,
            "processedCount": 0,
            "totalCount": len(decisions),
            "savedCount": 0,
            "skippedCount": 0,
            "failedCount": 0,
            "activity": f"Submitting 0 of {len(decisions)} reports...",
            "results": [],
            "undoId": None,
            "createdAtTs": time.time(),
        }

    sync_mode = (request.args.get("sync") or "").strip().lower() in ("1", "true", "yes")
    if sync_mode:
        _execute_bulk_submit(submission_id, batch_id, user, decisions)
    else:
        t = threading.Thread(target=_execute_bulk_submit, args=(submission_id, batch_id, user, decisions), daemon=True)
        t.start()

    with _BATCH_LOCK:
        sub_state = dict(BULK_SUBMISSIONS[submission_id])

    return jsonify({"success": True, **sub_state}), 202 if not sync_mode else 200


@bulk_reports_bp.route("/api/academic/transcripts/bulk/submit/<submission_id>/status", methods=["GET"])
def bulk_submit_status(submission_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    with _BATCH_LOCK:
        sub = BULK_SUBMISSIONS.get(submission_id)
        if not sub:
            return jsonify({"error": {"code": "NOT_FOUND", "message": "Submission status not found."}}), 404
        if user.get("role") == "teacher" and sub.get("ownerId") != user.get("id"):
            return jsonify({"error": {"code": "FORBIDDEN", "message": "Permission denied."}}), 403
        payload = dict(sub)
    return jsonify({"success": True, **payload})


@bulk_reports_bp.route("/api/academic/transcripts/bulk/undo/<undo_id>", methods=["POST"])
def bulk_undo_submit(undo_id: str):
    srv = _srv()
    user = srv._resolve_transcript_user()
    if not user:
        return jsonify({"error": {"code": "UNAUTHORIZED", "message": "Authentication required"}}), 401
    if user.get("role") not in ("teacher", "admin", "principal", "superadmin"):
        return jsonify({"error": {"code": "FORBIDDEN", "message": "Permission denied"}}), 403

    with _BATCH_LOCK:
        entry = BULK_UNDO_LEDGER.get(undo_id)
        if not entry or time.time() - entry.get("createdAt", 0) > BULK_UNDO_WINDOW_SECONDS:
            BULK_UNDO_LEDGER.pop(undo_id, None)
            return jsonify({"error": {"code": "UNDO_WINDOW_EXPIRED", "message": "The 5-second Undo window has expired."}}), 409
        if user.get("role") == "teacher" and entry.get("uploaderId") != user.get("id"):
            return jsonify({"error": {"code": "FORBIDDEN", "message": "Only the submitting teacher can undo this batch."}}), 403

    created_ids = set(entry.get("createdIds") or [])
    transcripts = srv.load_transcripts()

    # Safety check: ensure no Principal review or modification happened on any created report
    for tr in transcripts:
        if tr.get("id") in created_ids:
            if (tr.get("workflow") or "").lower() != "pending_approval":
                return jsonify({
                    "error": {
                        "code": "REVIEW_IN_PROGRESS",
                        "message": "Cannot undo because at least one report has already been reviewed by the Principal.",
                    }
                }), 409

    remaining = [t for t in transcripts if t.get("id") not in created_ids]
    for prev in entry.get("replaced") or []:
        remaining.insert(0, prev)
    srv.save_transcripts(remaining)

    for fname in entry.get("storedFileNames") or []:
        try:
            fpath = os.path.join(srv.TRANSCRIPTS_UPLOAD_DIR, os.path.basename(fname))
            if os.path.isfile(fpath):
                os.remove(fpath)
        except Exception:
            pass

    with _BATCH_LOCK:
        BULK_UNDO_LEDGER.pop(undo_id, None)

    try:
        srv.ACADEMIC.audit(
            user.get("id") or "TCH-2024-042",
            user.get("role") or "teacher",
            "BULK_REPORT_BATCH_UNDONE",
            "transcript_batch",
            undo_id,
            f"Reversed bulk submission of {len(created_ids)} report(s)",
            {"undoneCount": len(created_ids)},
        )
    except Exception:
        pass

    return jsonify({
        "success": True,
        "undoneCount": len(created_ids),
        "message": f"Restored previous state for {len(created_ids)} report(s).",
    })
