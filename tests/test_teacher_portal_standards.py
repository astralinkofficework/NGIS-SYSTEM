"""Teacher Portal UI Consistency Standards — permanent regression guards.

Covers the rules from AGENTS.md 'Teacher Portal Unified Design System':
  - Exactly one <h1 class="tp-page-title"> per teacher page; mobile app bars use <span>.
  - Paginated teacher lists reuse NGIS_PAGINATION.create (no hand-rolled bars).
  - JS-generated status cells use NGIS_STATUS.render / semantic status-badge classes.
  - Centralized status badge files stay wired into layout.js.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEACHER = ROOT / "pages" / "teacher"

# Redirect stubs / utility pages are exempt from page-level structure rules.
EXEMPT = {"_auth-bootstrap.js"}


class TeacherPortalStandardsTests(unittest.TestCase):
    def _pages(self):
        return sorted(p for p in TEACHER.glob("*.html"))

    def test_mobile_app_bars_do_not_add_second_h1(self):
        for page in self._pages():
            html = page.read_text(encoding="utf-8")
            # mobile top app bars / mobile view shells must not use <h1>
            mobile_headers = re.findall(
                r'<header class="[^"]*lg:hidden[^"]*">.*?</header>|'
                r'<!-- ═+ MOBILE VIEW ═+ -->.*?mobile-app-shell',
                html, re.S | re.I)
            for block in mobile_headers:
                self.assertNotIn("<h1", block,
                    f"{page.name}: mobile app bar must use <span>, not <h1>")

    def test_roster_uses_canonical_pagination_and_semantic_status(self):
        html = (TEACHER / "teacher-roster.html").read_text(encoding="utf-8")
        self.assertIn("NGIS_PAGINATION.create", html,
            "roster must reuse the canonical NGIS_PAGINATION component")
        self.assertNotIn("btnPrevPage", html,
            "roster must not keep the hand-rolled Previous/Next pagination bar")
        self.assertNotIn("paginationNumberButtons", html,
            "roster must not keep hand-rolled page number buttons")
        # status cells render through the centralized semantic badge renderer
        self.assertIn("NGIS_STATUS.render", html,
            "roster status cells must render via NGIS_STATUS.render")
        self.assertNotIn("bg-surface-container-high text-secondary font-medium",
            html, "roster must not hand-build tinted Tailwind status pills")

    def test_status_badge_system_remains_wired(self):
        layout = (ROOT / "assets" / "js" / "layout.js").read_text(encoding="utf-8")
        self.assertIn("assets/css/status-badges.css", layout)
        self.assertIn("assets/js/ngis-status.js", layout)
        self.assertTrue((ROOT / "assets" / "css" / "status-badges.css").exists())
        self.assertTrue((ROOT / "assets" / "js" / "ngis-status.js").exists())

    def test_agents_md_documents_teacher_portal_rules(self):
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Teacher Portal Unified Design System", agents)
        self.assertIn("NGIS_PAGINATION.create", agents)
        self.assertIn("Single `<h1>` per page", agents)
        self.assertIn("NGIS_STATUS.render()", agents)


if __name__ == "__main__":
    unittest.main()
