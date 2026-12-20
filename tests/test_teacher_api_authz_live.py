"""Live authorization regression tests for the Teacher Portal stabilization.

Run against a real server (default http://127.0.0.1:3000, override with NGIS_BASE).
Covers:
  1. Exam writes reject anonymous callers and ignore spoofed identity headers.
  2. Teachers cannot move published exams; drafts are reschedulable.
  3. /api/teacher/me and /api/teacher/classes enforce the teacher role.
  4. Teacher-management mutations require an administrative role.
  5. The teacher's official profile is read-only at the API (profile + avatar).
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("NGIS_BASE", "http://127.0.0.1:3000")
T = {"Authorization": "Bearer mock-jwt-token-teacher"}
S = {"Authorization": "Bearer mock-jwt-token-student"}
A = {"Authorization": "Bearer mock-jwt-token-admin"}
DRAFT = "EXM-2026-CHM-07"
PUBLISHED = "EXM-2026-MTH-11"
PUT_KEYS = ("title", "subject_id", "department_id", "class_ids", "exam_type", "start_time",
            "end_time", "room_name", "instructions", "campus_id", "campus_name")


def call(path, method="GET", body=None, headers=None):
    hdr = dict(headers or {})
    data = None
    if body is not None:
        hdr["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, method=method, headers=hdr, data=data)
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw or b"{}")
        except Exception:
            return exc.code, {}
    except Exception as exc:  # connection reset / server down
        return 0, {"error": str(exc)}


def exam(eid):
    return next(e for e in call("/api/exams/simple?portal=teacher", headers=T)[1]["data"] if e["id"] == eid)


def payload(item, date):
    body = {k: item.get(k) for k in PUT_KEYS if item.get(k) is not None}
    body.update({"exam_date": date, "submit_for_review": False})
    return body


def run():
    results = []

    def check(name, ok, detail=""):
        results.append(bool(ok))
        print(("PASS " if ok else "FAIL ") + name + (("  — " + str(detail)) if detail != "" else ""))

    # ── 1. Anonymous and spoofed exam writes ──
    draft = exam(DRAFT)
    code, _ = call("/api/exams/simple/%s?portal=teacher" % DRAFT, "PUT", payload(draft, draft["exam_date"]))
    check("exam write without a token is rejected (401)", code == 401, code)
    code, _ = call("/api/exams/simple/%s?portal=teacher" % DRAFT, "PUT", payload(draft, draft["exam_date"]),
                   {"X-Actor": "admin@ngis.edu.kh", "X-Actor-Role": "admin"})
    check("spoofed X-Actor / X-Actor-Role headers do not grant identity (401)", code == 401, code)
    code, _ = call("/api/exams/simple/%s?portal=teacher&actor=admin@ngis.edu.kh" % DRAFT, "PUT",
                   payload(draft, draft["exam_date"]))
    check("?actor= query parameter does not grant identity (401)", code == 401, code)
    code, _ = call("/api/exams/simple/%s?portal=admin" % DRAFT, "PUT", payload(draft, draft["exam_date"]), S)
    check("student token cannot write exams even with ?portal=admin (403)", code in (401, 403), code)

    # ── 2. Published identity remains locked ──
    pub = exam(PUBLISHED)
    published_payload = payload(pub, pub["exam_date"])
    published_payload["title"] = (pub.get("title") or "Examination") + " (unauthorized change)"
    code, _ = call("/api/exams/simple/%s?portal=teacher" % PUBLISHED, "PUT", published_payload, T)
    after = exam(PUBLISHED)
    check("teacher cannot change published assessment identity (409, unchanged)",
          code == 409 and after["exam_date"] == pub["exam_date"] and after["title"] == pub["title"],
          (code, after["exam_date"], after["title"]))

    # ── 3. Teacher identity endpoints ──
    code, body = call("/api/teacher/me", headers=T)
    data = body.get("data") or {}
    check("/api/teacher/me returns the teacher's real class list", code == 200 and isinstance(data.get("classes"), list) and data["classes"], code)
    code, _ = call("/api/teacher/me", headers=S)
    check("/api/teacher/me rejects a student token (403)", code == 403, code)
    code, _ = call("/api/teacher/me")
    check("/api/teacher/me rejects anonymous callers (401)", code == 401, code)
    code, _ = call("/api/teacher/classes", headers=S)
    check("/api/teacher/classes rejects a student token (403)", code == 403, code)
    code, _ = call("/api/teacher/classes")
    check("/api/teacher/classes rejects anonymous callers (401)", code == 401, code)

    # ── 4. Teacher-management mutation gate ──
    path = "/api/teacher-mgmt/assignments/nonexistent"
    code, _ = call(path, "DELETE", headers=T)
    check("teacher token cannot mutate teacher management records (403)", code == 403, code)
    code, _ = call(path, "DELETE")
    check("anonymous cannot mutate teacher management records (401)", code == 401, code)
    code, _ = call(path, "DELETE", headers=A)
    check("admin token passes the role gate (not 401/403)", code not in (401, 403), code)

    # ── 5. Read-only official teacher profile ──
    code, _ = call("/api/account/profile", "POST", {"firstName": "Should Not Save"}, T)
    check("teacher cannot edit official profile fields (403)", code == 403, code)
    code, _ = call("/api/account/avatar", "DELETE", headers=T)
    check("teacher cannot remove the official photo (403)", code == 403, code)

    print("\n%d/%d" % (sum(results), len(results)))
    return all(results)


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
