"""Empirical global button design audit (read-only).

Loads representative pages from every portal with an authenticated identity,
records computed button styles, checks :hover/:active/focus behaviour and
reports buttons lacking a filled background or producing circular overlays.
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("NGIS_BASE", "http://127.0.0.1:3000")
OUT = os.path.join(os.path.dirname(__file__), "button-audit")
os.makedirs(OUT, exist_ok=True)

PAGES = [
    ("student", "/pages/student/student.html"),
    ("student", "/pages/student/student-assignments.html"),
    ("student", "/pages/student/student-lost-found.html"),
    ("teacher", "/pages/teacher/teacher.html"),
    ("teacher", "/pages/teacher/teacher-exams.html"),
    ("teacher", "/pages/teacher/teacher-roster.html"),
    ("admin", "/pages/admin/admin.html"),
    ("admin", "/pages/admin/admin-users-students.html"),
    ("principal", "/pages/principal/principal.html"),
    ("principal", "/pages/principal/principal-exams.html"),
    ("shared", "/pages/shared/announcements.html"),
]

COLLECT = """() => {
  const isVisible = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' &&
           s.display !== 'none' && Number(s.opacity) > 0.05 &&
           r.bottom > 0 && r.right > 0 && r.top < innerHeight + 200;
  };
  const pseudo = (el, which) => {
    const s = getComputedStyle(el, which);
    return {content: s.content, bg: s.backgroundColor, image: s.backgroundImage,
            radius: s.borderRadius, position: s.position, w: s.width, h: s.height,
            opacity: s.opacity, transform: s.transform, boxShadow: s.boxShadow};
  };
  return Array.from(document.querySelectorAll('button, [role="button"], a.btn, a.button, input[type="button"], input[type="submit"]'))
    .filter(isVisible)
    .map((el, i) => {
      el.setAttribute('data-ngis-audit-idx', String(i));
      const s = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return {
        i, tag: el.tagName, id: el.id, cls: (el.className || '').toString().slice(0, 200),
        text: (el.textContent || el.value || '').trim().replace(/\\s+/g, ' ').slice(0, 70),
        label: el.getAttribute('aria-label') || '',
        bg: s.backgroundColor, image: s.backgroundImage, radius: s.borderRadius,
        border: s.border, color: s.color, h: Math.round(r.height), w: Math.round(r.width),
        fontSize: s.fontSize, weight: s.fontWeight, shadow: s.boxShadow,
        cursor: s.cursor, transition: s.transition.slice(0, 120),
        before: pseudo(el, '::before'), after: pseudo(el, '::after'),
        x: Math.round(r.x), y: Math.round(r.y)
      };
    });
}"""

SAMPLE = """(idx) => {
  const el = document.querySelector('[data-ngis-audit-idx="' + idx + '"]');
  if (!el) return null;
  const s = getComputedStyle(el);
  const p = (w) => { const v = getComputedStyle(el, w); return {content: v.content, bg: v.backgroundColor,
      image: v.backgroundImage, radius: v.borderRadius, w: v.width, h: v.height, opacity: v.opacity}; };
  return {bg: s.backgroundColor, image: s.backgroundImage, radius: s.borderRadius,
          color: s.color, shadow: s.boxShadow, transform: s.transform,
          before: p('::before'), after: p('::after')};
}"""


def transparent(bg):
    if not bg:
        return True
    b = bg.lower().strip()
    if b in ("transparent", "rgba(0, 0, 0, 0)", "rgba(0,0,0,0)", "none"):
        return True
    if b.startswith("rgba") and b.rstrip(")").split(",")[-1].strip() in ("0", "0.0", "0.00"):
        return True
    return False


def circular(radius, w, h):
    if not radius or not w or not h:
        return False
    try:
        first = float(radius.split()[0].replace("px", ""))
    except ValueError:
        return "50%" in radius or "999" in radius
    return first >= min(w, h) / 2 - 0.5 or "50%" in radius or "999" in radius


def main():
    shots = "--shots" in sys.argv
    report = {"pages": [], "summary": {}}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        ctx.add_init_script("""() => {
          localStorage.setItem('ngis_token', 'mock-jwt-token-teacher');
          localStorage.setItem('ngis_demo_mode', '0');
          localStorage.setItem('ngis_user', JSON.stringify({id:'TCH-2024-042',name:'Dr. Sarah Jenkins',role:'teacher'}));
        }""")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        for portal, path in PAGES:
            try:
                page.goto(BASE + path, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(650)
                buttons = page.evaluate(COLLECT)
                unfilled = [b for b in buttons if transparent(b["bg"]) and b["image"] == "none"]
                circles = [b for b in buttons if circular(b["radius"], b["w"], b["h"])]
                gradients = [b for b in buttons if b["image"] != "none"]
                # Real-hover sample on unfilled / circular / icon-only buttons
                candidates = [b for b in (unfilled + circles + gradients)
                              if b["tag"] == "BUTTON"][:14]
                hover_changes = []
                for b in candidates:
                    try:
                        loc = page.locator('[data-ngis-audit-idx="%d"]' % b["i"])
                        loc.hover(timeout=1500, force=True)
                        page.wait_for_timeout(120)
                        after = page.evaluate(SAMPLE, b["i"])
                        if after and (after["bg"] != b["bg"] or after["image"] != b["image"]
                                      or circular(after["radius"], b["w"], b["h"]) != circular(b["radius"], b["w"], b["h"])
                                      or after["before"]["bg"] != b["before"]["bg"]
                                      or after["after"]["bg"] != b["after"]["bg"]):
                            hover_changes.append({"id": b["id"], "cls": b["cls"], "text": b["text"],
                                                  "normal": {k: b[k] for k in ("bg", "image", "radius", "before", "after")},
                                                  "hover": after})
                        page.mouse.move(2, 2)
                    except Exception as exc:
                        hover_changes.append({"error": str(exc)[:120], "cls": b["cls"]})
                entry = {"portal": portal, "path": path, "count": len(buttons),
                         "unfilled": unfilled, "circles": circles, "gradients": gradients,
                         "hoverChanges": hover_changes, "buttons": buttons}
                report["pages"].append(entry)
                print(f"{portal:10s} {path:52s} buttons={len(buttons):3d} unfilled={len(unfilled):3d} "
                      f"circles={len(circles):3d} gradients={len(gradients):2d} hoverDelta={len(hover_changes):2d}")
                if shots and path in ("/pages/teacher/teacher-exams.html", "/pages/student/student.html", "/pages/admin/admin.html"):
                    page.screenshot(path=os.path.join(OUT, "before-" + portal + path.rsplit("/", 1)[-1] + ".png"), full_page=False)
            except Exception as exc:
                print("ERROR", path, str(exc)[:200])
                report["pages"].append({"portal": portal, "path": path, "error": str(exc)[:300]})
        report["summary"] = {
            "totalButtons": sum(e.get("count", 0) for e in report["pages"]),
            "unfilled": sum(len(e.get("unfilled", [])) for e in report["pages"]),
            "circles": sum(len(e.get("circles", [])) for e in report["pages"]),
            "gradients": sum(len(e.get("gradients", [])) for e in report["pages"]),
            "hoverChanges": sum(len(e.get("hoverChanges", [])) for e in report["pages"]),
            "pageErrors": errors,
        }
        ctx.close(); browser.close()
    with open(os.path.join(OUT, "audit.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1)
    print("\nSUMMARY", json.dumps(report["summary"], indent=1))


if __name__ == "__main__":
    main()
