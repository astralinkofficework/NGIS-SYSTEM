# -*- coding: utf-8 -*-
"""Responsive probe: Teacher Teaching Schedule (teacher-calendar.html).

Verifies the schedule-first redesign across desktop, tablet and mobile:
  - Full timetable structure always rendered (empty OR populated data)
  - Desktop weekly grid >= 641px, mobile daily schedule <= 640px
  - Lesson cells show Subject + Class + Room (no teacher info)
  - No horizontal page overflow at any width
  - Empty cells contain no placeholder text
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_TEST_BASE", "http://127.0.0.1:3000")
PAGE = BASE + "/pages/teacher/teacher-calendar.html"

WIDTHS = [1920, 1440, 1280, 1024, 900, 768, 640, 430, 390, 375, 320]

failures = []


def check(label, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print("  [%s] %s%s" % (status, label, (" - " + detail) if detail and not cond else ""))
    if not cond:
        failures.append(label + (" :: " + detail if detail else ""))


def probe(width, populated):
    tag = "populated" if populated else "empty"
    print("w=%d (%s)" % (width, tag))
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": 900})
        if populated:
            # Demo session user mapped to the seeded timetable teacher (t_SJ)
            pg.add_init_script(
                "try{localStorage.setItem('ngis_user', JSON.stringify("
                "{name:'Dr. Sarah Jenkins', role:'teacher', id:'TCH-2024-042'}));}catch(e){}"
            )
        else:
            # Simulate an authenticated teacher who matches NO catalog teacher
            def handle(route):
                if "/api/teacher/me" in route.request.url:
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({"data": {"teacher": {"id": "TCH-XXXX", "name": "Unmapped Teacher", "department": "Music", "subjects": ["Music"]}}}),
                    )
                elif "/api/timetable/published/teacher" in route.request.url:
                    route.fulfill(status=404, content_type="application/json", body=json.dumps({"success": False}))
                else:
                    route.continue_()
            pg.route("**/*", handle)
        pg.goto(PAGE, wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(2600)

        body = pg.evaluate("document.body")

        # 1. Simple title only
        h1 = pg.evaluate("document.querySelectorAll('h1').length")
        check("single h1", h1 == 1, "found %d" % h1)
        title = pg.evaluate(
            "(document.querySelector('.ts-title') || document.querySelector('.tp-page-title') || {}).textContent || ''"
        )
        check("title = Teaching Schedule", title.strip() == "Teaching Schedule", title)

        # 2. Removed elements
        for bad in ["exportTeacherICS", "switchTeacherView", "ttw-summary", "calGrid",
                    "teacherWorkloadKpi", "classBreakdownCard", "Print Timetable", "Export (.ICS)"]:
            found = pg.evaluate("document.body.innerHTML.indexOf(%r) !== -1" % bad)
            check("removed: %s" % bad, not found)

        # 3. Structure always rendered
        mobile = width <= 640
        if mobile:
            m_visible = pg.evaluate("getComputedStyle(document.querySelector('.ttw-mobile')).display !== 'none'")
            check("mobile schedule visible", m_visible)
            chips = pg.evaluate("document.querySelectorAll('.ttw-day-chip').length")
            check("day selector chips", chips >= 5, "chips=%d" % chips)
            rows = pg.evaluate("document.querySelectorAll('.ttw-m-row').length")
            check("daily period rows", rows >= 8, "rows=%d" % rows)
            breaks = pg.evaluate("document.querySelectorAll('.ttw-m-break').length")
            check("break/lunch rows", breaks >= 1, "breaks=%d" % breaks)
        else:
            d_visible = pg.evaluate("getComputedStyle(document.querySelector('.ttw-desktop')).display !== 'none'")
            check("weekly grid visible", d_visible)
            heads = pg.evaluate("document.querySelectorAll('.ttw-head').length")
            check("day headers", heads >= 6, "heads=%d" % heads)
            cells = pg.evaluate("document.querySelectorAll('.ttw-cell').length")
            check("period cells", cells >= 30, "cells=%d" % cells)
            breaks = pg.evaluate("document.querySelectorAll('.ttw-break').length")
            check("break/lunch rows", breaks >= 1, "breaks=%d" % breaks)
            # empty cells have no text
            empty_text = pg.evaluate(
                "Array.from(document.querySelectorAll('.ttw-empty')).some(e => e.textContent.trim().length > 0)"
            )
            check("empty cells have no placeholder text", not empty_text)

        # 4. Lesson cell content policy (populated only)
        if populated:
            lessons = pg.evaluate("document.querySelectorAll('.ttw-lesson').length")
            check("lessons rendered", lessons >= 6, "lessons=%d" % lessons)
            names = pg.evaluate(
                "Array.from(document.querySelectorAll('.ttw-lesson-name')).map(e=>e.textContent.trim())"
            )
            check("subject names shown", all(n and n != "None" for n in names), str(names[:3]))
            metas = pg.evaluate(
                "Array.from(document.querySelectorAll('.ttw-lesson-meta')).map(e=>e.textContent.trim())"
            )
            bad_meta = [m for m in metas if not m or ("·" in m and len(m.split("·")) > 2)]
            check("meta = Class · Room only", not bad_meta, str(metas[:3]))

        # 5. No horizontal page overflow
        overflow = pg.evaluate(
            "document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        check("no horizontal page overflow", overflow <= 1, "overflow=%dpx" % overflow)

        pg.close()
        b.close()


def main():
    for w in WIDTHS:
        probe(w, populated=True)
    # Mandatory: structure must survive completely empty schedule data
    for w in (1440, 768, 375):
        probe(w, populated=False)

    print("")
    print("TOTAL FAILURES: %d" % len(failures))
    for f in failures:
        print("  - %s" % f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
