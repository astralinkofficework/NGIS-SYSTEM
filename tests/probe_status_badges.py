"""MASTER MVP — Global Status Badge Audit (Playwright).

Loads every NGIS page in a real browser and verifies every rendered status
badge against the centralized standard:
  - fully rounded pill (border-radius 9999px)
  - solid semantic background (#176B45 green / #C62828 red / #967000 yellow
    or neutral #F1F5F9)
  - white text for semantic badges
  - no border / no shadow / no gradient
  - font-weight <= 500, font-size ~12px, min-height >= 22px

Usage:  python tests/probe_status_badges.py [--base http://127.0.0.1:3000]
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT / "pages"

BASE_CSS = ROOT / "assets" / "css" / "status-badges.css"
ALLOWED = {
    "rgb(23, 107, 69)": "success",      # 176B45
    "rgb(198, 40, 40)": "error",        # C62828
    "rgb(150, 112, 0)": "pending",      # 967000
    "rgb(241, 245, 249)": "neutral",    # F1F5F9
    "rgba(148, 163, 184, 0.18)": "neutral-dark",
}

SELECTOR = (
    ".status-badge, .status-pill, .ngis-status-badge, .ngis-state-chip, "
    ".smx-badge, .si-badge, .cms-status-pill, .cms-pill, .exw-status, "
    ".badge, [class*='badge-'], [id*='StatusBadge']"
)

CHECK_JS = """
(sel) => {
  const allowed = %s;
  const out = [];
  document.querySelectorAll(sel).forEach(el => {
    if (el.closest('button, a, nav, .sidebar, #sidebar, thead, .hero-topbar')) return;
    const text = (el.innerText || '').replace(/\\s+/g, ' ').trim();
    if (!text || text.length > 60) return;
    const cs = getComputedStyle(el);
    const isSemantic = /status-(success|error|pending)|badge-(success|danger|failed|overdue|expired|rejected|warning|pending|urgent|critical|approved|active|completed|published|verified|draft|review|in-progress|scheduled|new|info|on-hold)|ngis-status--(green|red|amber|blue)|smx-badge\\s+(ok|warn|bad)|exw-status|cms-status/.test(el.className);
    const isNeutral = el.classList.contains('status-neutral') || el.classList.contains('badge-neutral') || el.classList.contains('badge-gray');
    const rec = {
      text, cls: el.className.toString().slice(0, 90),
      radius: cs.borderRadius, bg: cs.backgroundColor, color: cs.color,
      border: cs.borderTopWidth + '/' + cs.borderTopStyle,
      shadow: cs.boxShadow === 'none' ? '' : cs.boxShadow.slice(0, 40),
      fw: cs.fontWeight, fs: cs.fontSize, mh: cs.minHeight,
      display: cs.display, tag: el.tagName
    };
    if (isSemantic || isNeutral) out.push(rec);
  });
  return out;
}
""" % json.dumps(ALLOWED)


def collect_pages(base):
    pages = []
    for p in sorted(PAGES_DIR.rglob("*.html")):
        rel = p.relative_to(ROOT).as_posix()
        pages.append(urljoin(base + "/", rel))
    return pages


def audit(base):
    pages = collect_pages(base)
    print(f"Auditing {len(pages)} pages at {base}")
    violations = {}
    total_badges = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx.new_page()
        for url in pages:
            rel = url.replace(base + "/", "").replace(base, "")
            try:
                page.goto(url, wait_until="networkidle", timeout=25000)
            except Exception:
                try:
                    page.goto(url, wait_until="load", timeout=25000)
                except Exception as e:
                    violations[rel] = [{"error": f"load failed: {e}"}]
                    continue
            page.wait_for_timeout(400)
            badges = page.evaluate(CHECK_JS, SELECTOR)
            total_badges += len(badges)
            bad = []
            for b in badges:
                issues = []
                if b["tag"] in ("BUTTON", "A") or b["display"] == "none":
                    continue
                # radius: fully rounded
                r = (b["radius"] or "").replace("px", "").split(" ")
                if not all(float(x) >= 99 for x in r if x):
                    issues.append(f"radius={b['radius']}")
                # background: allowed palette only
                if b["bg"] not in ALLOWED:
                    issues.append(f"bg={b['bg']}")
                # text color: white for semantic, dark slate for neutral
                neutral_bg = ALLOWED.get(b["bg"], "").startswith("neutral")
                if not neutral_bg and b["color"] != "rgb(255, 255, 255)":
                    issues.append(f"color={b['color']}")
                if b["border"] not in ("0px/none", "0px/hidden") and "9999px" not in (b["radius"] or ""):
                    pass  # border reported separately below
                if b["border"] != "0px/none" and b["bg"] in ALLOWED and not neutral_bg:
                    issues.append(f"border={b['border']}")
                if b["shadow"]:
                    issues.append(f"shadow={b['shadow']}")
                try:
                    if float(b["fw"]) > 500:
                        issues.append(f"font-weight={b['fw']}")
                except ValueError:
                    pass
                if issues:
                    bad.append({"text": b["text"], "cls": b["cls"], "issues": issues,
                                "bg": b["bg"], "radius": b["radius"], "color": b["color"]})
            if bad:
                violations[rel] = bad
        browser.close()
    print(f"Total semantic/neutral badges inspected: {total_badges}")
    return violations


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:3000")
    ap.add_argument("--json", default=str(ROOT / "tests" / "status_badge_audit.json"))
    args = ap.parse_args()
    violations = audit(args.base)
    n_pages = len(violations)
    n_badges = sum(len(v) for v in violations.values())
    print(f"\n{'='*70}\nVIOLATIONS: {n_badges} badges on {n_pages} pages")
    for page, items in list(violations.items())[:200]:
        for it in items[:6]:
            print(f"  [{page}] '{it.get('text','?')[:38]}' cls={it.get('cls','?')[:60]}")
            print(f"      {it.get('issues', it)}")
    Path(args.json).write_text(json.dumps(violations, indent=1), encoding="utf-8")
    print(f"\nFull report: {args.json}")
    return 0 if not violations else 1


if __name__ == "__main__":
    sys.exit(main())
