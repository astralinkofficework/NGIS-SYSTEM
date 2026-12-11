#!/usr/bin/env python3
"""
NGIS-SYSTEM — Permanent Branding Regression Tests (DEMO environment)
====================================================================
Run: python3.11 tools/test_branding.py

Asserts on RENDERED pages (what clients actually see), not source files:
  B1  Document title contains the configured brand, never the old brand.
  B2  Rendered body text never mentions the old school name or domain.
  B3  No original-school logo/crest/ministry assets are referenced by <img>.
  B4  Login page exposes a subtle demo indicator and portal demo pills.
  B5  /api/branding serves the centralized configuration.
Exit code 0 = pass.
"""
import sys
import json
import urllib.request
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:3000"
OLD_BRAND = ["New Gateway", "NGIS —", "NGIS ·", "ngis.edu.kh", "ngis-crest", "ngis-seal", "LOGO NGIS", "moeys"]
OLD_LOGO = r"ngis-|LOGO NGIS|moeys|crest"

PAGES = [
    "index.html",
    "pages/student/student.html", "pages/student/student-grades.html",
    "pages/teacher/teacher.html", "pages/teacher/teacher-roster.html",
    "pages/principal/principal.html", "pages/admin/admin.html",
    "pages/admin/admin-school-information.html", "pages/shared/department.html",
]

def main():
    with urllib.request.urlopen(BASE + "/api/branding") as r:
        cfg = json.load(r)["data"]
    assert cfg["shortName"] == "DEMO" and cfg["demoMode"] is True, "branding config invalid"

    failures = []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for url in PAGES:
            pg = b.new_page(viewport={"width": 1280, "height": 800})
            pg.goto(f"{BASE}/{url}", wait_until="networkidle", timeout=30000)
            pg.wait_for_timeout(1200)
            label = url
            title = pg.title()
            if "DEMO" not in title and "School" not in title:
                failures.append((label, f"B1 title unexpected: {title!r}"))
            for old in OLD_BRAND:
                if old in title:
                    failures.append((label, f"B1 old brand in title: {title!r}"))
            body = pg.inner_text("body")
            for old in ("New Gateway", "ngis.edu.kh"):
                if old in body:
                    failures.append((label, f"B2 old brand in body: {old!r}"))
            badimg = pg.evaluate(
                "() => [...document.images].map(i => i.currentSrc || i.src)"
                ".filter(s => /ngis-crest|ngis-seal|LOGO NGIS|moeys/i.test(s))")
            if badimg:
                failures.append((label, f"B3 old logo images: {badimg[:2]}"))
            if url == "index.html":
                if not pg.locator(".demo-tag, .p-demo-badge").count():
                    failures.append((label, "B4 no subtle demo indicator on login"))
                if pg.locator(".demo-pill").count() < 4:
                    failures.append((label, "B4 portal demo pills missing"))
            pg.close()
        b.close()

    if failures:
        print(f"BRANDING FAILURES ({len(failures)}):")
        for label, msg in failures:
            print(f"  ✗ {label}: {msg}")
        sys.exit(1)
    print(f"BRANDING OK — {len(PAGES)} pages, config={cfg['fullName']} ({cfg['environment']})")

if __name__ == "__main__":
    main()
