"""Teacher design ownership and upload feedback regression contracts."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TeacherDesignTests(unittest.TestCase):
    def test_teacher_boundaries_use_shared_dimensions(self):
        for page in (ROOT / 'pages/teacher').rglob('*.html'):
            for classes in re.findall(r'class="([^"]+)"', page.read_text(encoding='utf-8')):
                if 'tp-workspace' in classes.split():
                    self.assertNotRegex(classes, r'max-w-\[|\b(?:lg:|sm:)?(?:px|py|pb|p)-\d', page.name)

    def test_table_dimensions_have_one_owner(self):
        css = (ROOT/'assets/css/teacher-portal.css').read_text(encoding='utf-8')
        self.assertNotIn('.tp-table tbody td',css)
        self.assertIn('--tp-page-gutter: 12px',css)
        self.assertIn('--tp-page-gutter: 32px',css)

    def test_dashboard_does_not_reserve_dock_twice(self):
        css=(ROOT/'pages/teacher/css/teacher-workspace.css').read_text(encoding='utf-8')
        self.assertNotIn('--bottomnav-h',css)
        self.assertNotIn('max-width: 1360px',css)

    def test_legacy_padding_excludes_teacher_without_raising_specificity(self):
        css=(ROOT/'assets/css/ui-cleanup.css').read_text(encoding='utf-8')
        start=css.index('/* Standardized responsive padding')
        block=css[start:css.index('/*',css.index('\n}\n',css.index('@media (max-width: 768px)',start))+3)]
        self.assertNotIn('body[data-role="teacher"] .page',block)
        self.assertEqual(block.count(':where(body:not([data-role="teacher"]):not([data-portal="teacher"])) .page,'),3)

    def test_existing_bulk_workflow_is_preserved(self):
        html=(ROOT/'pages/teacher/teacher-reports.html').read_text(encoding='utf-8')
        engine=(ROOT/'assets/js/bulk-reports-wizard.js').read_text(encoding='utf-8')
        self.assertIn('showStep(3)',engine)
        self.assertIn('id="bwChecklist"',html)
        self.assertIn('/api/academic/transcripts/bulk/upload',engine)
        self.assertIn('DUPLICATE',engine.upper())

    def test_roster_keeps_its_academic_context(self):
        html=(ROOT/'pages/teacher/teacher-roster.html').read_text(encoding='utf-8')
        self.assertIn('id="rosterAcademicYearContext" data-ngis-header-context',html)
        self.assertIn("'Academic year ' + rosterAcademicYear",html)

    def test_component_owners_keep_recovery_usable_without_utility_css(self):
        teacher=(ROOT/'assets/css/teacher-portal.css').read_text(encoding='utf-8')
        self.assertIn('body[data-role="teacher"] :is(.tp-workspace, .tp-table-card).flex-col',teacher)
        state=(ROOT/'assets/css/compact-tables.css').read_text(encoding='utf-8')
        self.assertIn('.ngis-table-state[hidden], .ngis-table-region[hidden]',state)
        roster=(ROOT/'pages/teacher/teacher-roster.html').read_text(encoding='utf-8')
        self.assertLess(roster.index('id="rosterTableState"'),roster.index('id="rosterTableScroll"'))

    def test_header_engine_preserves_dynamic_hooks(self):
        engine=(ROOT/'assets/js/teacher-portal.js').read_text(encoding='utf-8')
        self.assertIn("if (h1.id)",engine)
        self.assertIn("data-ngis-header-context",engine)
        self.assertIn('normalizeTeacherControls',engine)
        self.assertIn("if (r) return r === \"teacher\"",engine)


if __name__=='__main__':
    unittest.main()
