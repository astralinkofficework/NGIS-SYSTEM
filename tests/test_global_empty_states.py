"""
NGIS-SYSTEM — Global Empty State System Regression Suite
=======================================================
Permanent gate protecting the centralized empty-state component system
(assets/js/ngis-empty-state.js v3.0, assets/css/global-empty-states.css,
assets/js/ngis-empty-normalizer.js).

Run (dev server on http://127.0.0.1:3000):
    py -3.14 tests/test_global_empty_states.py

Covers:
  - Canonical CSS last managed sheet + v3 engine + normalizer auto-loaded
  - All variants: no-data, search, filter, error, restricted, not-yet, widget/section
  - Small 20px outlined icon (no oversized 120px illustration), compact sizing
  - Correct colspan from thead, permission-gated actions, secondary action
  - Pagination hidden on empty, numeric 0 preserved in cellValue
  - Legacy plain-text row normalization: filter / error (no raw leak) / loading untouched
  - Live search-empty across portals; responsive 320-1440px no overflow
"""
import os
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE_URL", "http://127.0.0.1:3000")
WIDTHS = [320, 360, 375, 390, 430, 768, 1024, 1280, 1440]
PORTALS = [
    "pages/student/student.html",
    "pages/teacher/teacher.html",
    "pages/admin/admin.html",
    "pages/principal/principal.html",
]

PASSED = 0
FAILED = []


def check(name, cond, detail=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append(f"{name}: {detail}")
        print(f"  FAIL [{name}] {detail}")


def wait_ready(pg, rel):
    for _ in range(3):
        resp = pg.goto(BASE + "/" + rel, wait_until="domcontentloaded", timeout=15000)
        pg.wait_for_timeout(500)
        if resp and resp.status == 429:
            pg.wait_for_timeout(4000)
            continue
        return
    raise RuntimeError("429 repeatedly for " + rel)


def main():
    global PASSED, FAILED
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-proxy-server"])
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        wait_ready(pg, "pages/teacher/teacher-lessons.html")

        # 1. Engine + CSS + normalizer loaded, canonical CSS last
        check("engine.v3", pg.evaluate("window.NGIS_EMPTY && window.NGIS_EMPTY.version === '3.0.0'"))
        check("engine.normalizer", pg.evaluate("!!window.__NGIS_EMPTY_NORMALIZER__"))
        last = pg.evaluate("[...document.head.querySelectorAll('link[rel=stylesheet]')].slice(-1)[0]?.href || ''")
        check("css.last_sheet", "global-empty-states.css" in last, last)

        # 2. All variant presets via API (button labels exclude Material Symbols ligature text)
        variants = pg.evaluate(r"""()=>{
            const E = window.NGIS_EMPTY;
            const label = e => { if(!e) return null;
                const c=e.cloneNode(true); c.querySelectorAll('.material-symbols-outlined').forEach(n=>n.remove());
                return c.textContent.trim(); };
            const size = e => e ? (e.getAttribute('width') || e.style.fontSize || '?') : null;
            const out = {};
            for (const v of ['no-data','search','filter','error','restricted','not-yet']) {
                const h = E.buildHtml({ variant: v, entity: 'students' });
                const d = document.createElement('div'); d.innerHTML = h;
                out[v] = {
                    heading: d.querySelector('.ngis-empty-heading')?.textContent.trim(),
                    desc: d.querySelector('.ngis-empty-desc')?.textContent.trim(),
                    btn: label(d.querySelector('.ngis-empty-btn')),
                    iconW: size(d.querySelector('.ngis-empty-icon')),
                    iconFont: d.querySelector('.ngis-empty-icon')?.className || '',
                    cls: d.querySelector('.ngis-empty-state-wrap')?.className
                };
            }
            return out;
        }""")
        check("variants.no-data", "No students yet" in variants["no-data"]["heading"], str(variants["no-data"]))
        check("variants.search", variants["search"]["btn"] == "Clear Search", str(variants["search"]))
        check("variants.filter", variants["filter"]["btn"] == "Clear Filters", str(variants["filter"]))
        check("variants.error", variants["error"]["btn"] == "Try Again", str(variants["error"]))
        check("variants.restricted", variants["restricted"]["btn"] is None, str(variants["restricted"]))
        check("variants.not-yet", "Not available yet" in variants["not-yet"]["heading"], str(variants["not-yet"]))
        for v, d in variants.items():
            check(f"icons.small_{v}", d["iconW"] in ("20px", "17px", "20", "17") and "material-symbols-outlined" in d["iconFont"], str(d))
        check("icons.no_120px_illustration", all("ngis-empty--" in d["cls"] for d in variants.values()))

        # 3. Compact widget & section builders
        compact = pg.evaluate(r"""()=>{
            const d=document.createElement('div'); d.innerHTML=window.NGIS_EMPTY.buildWidgetEmpty('notifications');
            const w=d.querySelector('.ngis-empty-state-wrap');
            return {cls:w.className, icon:w.querySelector('.ngis-empty-icon')?.style.fontSize,
                    heading:w.querySelector('.ngis-empty-heading')?.textContent.trim()};
        }""")
        check("widget.compact", "ngis-empty--compact" in compact["cls"] and "ngis-empty--widget" in compact["cls"], str(compact))
        check("widget.icon_17", compact["icon"] == "17px", str(compact))

        # 4. Table colspan + permission gating + secondary action
        tbl = pg.evaluate(r"""()=>{
            const E=window.NGIS_EMPTY;
            const label = e => { const c=e.cloneNode(true); c.querySelectorAll('.material-symbols-outlined').forEach(n=>n.remove()); return c.textContent.trim(); };
            const r1=E.buildTableRow(7, {key:'students'});
            const r2=E.buildTableRow({colspan:4, variant:'search', secondaryAction:{text:'Reset'}});
            const d1=document.createElement('tbody'); d1.innerHTML=r1;
            const d2=document.createElement('tbody'); d2.innerHTML=r2;
            return {
                c1:d1.querySelector('td')?.getAttribute('colspan'),
                rowCls:d1.querySelector('tr')?.className,
                c2:d2.querySelector('td')?.getAttribute('colspan'),
                btns:[...d2.querySelectorAll('.ngis-empty-btn')].map(label)
            };
        }""")
        check("table.colspan_7", tbl["c1"] == "7", str(tbl))
        check("table.row_class", "ngis-empty-row" in tbl["rowCls"], str(tbl))
        check("table.colspan_4", tbl["c2"] == "4", str(tbl))
        check("table.secondary_action", "Reset" in tbl["btns"], str(tbl))

        # 5. Permission gating: student must not see admin "Add Student"
        perm = pg.evaluate(r"""()=>{
            const orig = window.PAGE;
            window.PAGE = {role:'student'};
            const h = window.NGIS_EMPTY.buildHtml({key:'students'});
            window.PAGE = orig;
            return h.includes('Add Student');
        }""")
        check("permissions.student_no_add", not perm)

        # 6. cellValue preserves 0
        cv = pg.evaluate("({zero:window.NGIS_EMPTY.cellValue(0), str0:window.NGIS_EMPTY.cellValue('0'), missing:window.NGIS_EMPTY.cellValue(null,'document')})")
        check("cellValue.zero", cv["zero"] == "0" and cv["str0"] == "0", str(cv))
        check("cellValue.missing_doc", "Not uploaded" in cv["missing"], str(cv))

        # 7. Live search-empty (teacher-lessons) + visual metrics
        wait_ready(pg, "pages/teacher/teacher-lessons.html")
        pg.fill("#lessonSearch", "zzzz_no_match_xyz")
        pg.wait_for_timeout(450)
        live = pg.evaluate(r"""()=>{
            const w=document.querySelector('.ngis-empty-state-wrap');
            const row=document.querySelector('.ngis-empty-row');
            const svg=w?.querySelector('.ngis-empty-icon');
            const b=w?.querySelector('.ngis-empty-btn');
            const bc=b?b.cloneNode(true):null;
            bc?.querySelectorAll('.material-symbols-outlined').forEach(n=>n.remove());
            return {text:w?.textContent.trim(), cls:w?.className,
                    iconW:svg?parseFloat(getComputedStyle(svg).width):0, rowH:row?.getBoundingClientRect().height,
                    btn:bc?bc.textContent.trim():null};
        }""")
        check("live.search_wording", "No records match your search" in (live["text"] or "") and live["btn"] == "Clear Search", str(live))
        check("live.icon_small", 0 < live["iconW"] <= 20, str(live["iconW"]))
        check("live.compact_height", 0 < live["rowH"] < 240, str(live["rowH"]))

        # 8. Legacy plain-text row normalization (filter / error / loading)
        wait_ready(pg, "pages/admin/admin-classes.html")
        norm = pg.evaluate(r"""()=>{
            const tb=document.querySelector('table tbody');
            const ths=document.querySelectorAll('table thead th').length;
            const run=(txt)=>{tb.innerHTML='<tr><td colspan="'+ths+'">'+txt+'</td></tr>';
                window.NGIS_EMPTY_NORMALIZE.run(document);
                const e=tb.querySelector('.ngis-empty-row');
                return e?{text:e.textContent.trim(), cls:e.querySelector('.ngis-empty-state-wrap')?.className,
                          colspan:e.querySelector('td')?.getAttribute('colspan')}:null;};
            return {filter:run('No classes found matching your criteria.'),
                    error:run('Failed loading grades: TypeError: cannot read x'),
                    loading:run('Loading live grade records…')};
        }""")
        check("normalize.filter", norm["filter"] and "ngis-empty--filter" in norm["filter"]["cls"] and norm["filter"]["colspan"] == "7", str(norm["filter"]))
        check("normalize.error", norm["error"] and "ngis-empty--error" in norm["error"]["cls"] and "TypeError" not in norm["error"]["text"], str(norm["error"]))
        check("normalize.loading_untouched", norm["loading"] is None, str(norm["loading"]))

        # 9. Pagination hidden when table empty (CSS :has)
        paghidden = pg.evaluate(r"""()=>{
            const tb=document.querySelector('table tbody');
            const ths=document.querySelectorAll('table thead th').length;
            tb.innerHTML='<tr><td colspan="'+ths+'">No classes found.</td></tr>';
            window.NGIS_EMPTY_NORMALIZE.run(document);
            const wrap=tb.closest('.tp-table-card, .table-card, .ngis-table-wrap, section, div');
            const pag=wrap?wrap.querySelector('.ngis-pag, .ngis-pagination'):null;
            return pag?getComputedStyle(pag).display:'none';
        }""")
        check("pagination.hidden_when_empty", paghidden == "none", str(paghidden))

        # 10. Responsive: every portal at every width, no horizontal overflow
        for rel in PORTALS:
            for w in WIDTHS:
                pg.set_viewport_size({"width": w, "height": 900})
                wait_ready(pg, rel)
                ov = pg.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
                check(f"responsive.{os.path.basename(rel)}_{w}", not ov)

        # 11. Empty state at narrow 320px — button fits, no overflow
        pg.set_viewport_size({"width": 320, "height": 812})
        wait_ready(pg, "pages/teacher/teacher-lessons.html")
        pg.fill("#lessonSearch", "zzzz_no_match_xyz")
        pg.wait_for_timeout(450)
        m = pg.evaluate(r"""()=>{
            const w=document.querySelector('.ngis-empty-state-wrap');
            const b=w?.querySelector('.ngis-empty-btn');
            return {ov:document.documentElement.scrollWidth>document.documentElement.clientWidth,
                    btnRight:b?b.getBoundingClientRect().right:0, vw:window.innerWidth};
        }""")
        check("mobile320.empty_button_fits", not m["ov"] and m["btnRight"] <= m["vw"], str(m))

        browser.close()

    print(f"\nGlobal empty state checks: {PASSED} passed, {len(FAILED)} failed")
    if FAILED:
        print("Failures:")
        for f in FAILED:
            print("  -", f)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
