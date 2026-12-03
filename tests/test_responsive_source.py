"""Integration contracts for shared responsive editors (no browser geometry claims)."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}


class Tree(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.nodes = []
        self.stack = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        item = {'tag': tag, 'attrs': dict(attrs), 'parent': self.stack[-1] if self.stack else None}
        self.nodes.append(item)
        if tag not in VOID:
            self.stack.append(item)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                break

    def by_id(self, element_id):
        return next(n for n in self.nodes if n['attrs'].get('id') == element_id)

    def children(self, node):
        return [n for n in self.nodes if n['parent'] is node]


class ResponsiveSourceTests(unittest.TestCase):
    def test_editors_keep_header_body_footer_as_siblings(self):
        for filename, panel_id, body_id in [
            ('teacher-submissions.html', 'scoringDrawer', 'drawerContent'),
            ('teacher-reports.html', 'transcriptPanel', 'transcriptPanelBody'),
        ]:
            with self.subTest(page=filename):
                text = (ROOT / 'pages/teacher' / filename).read_text(encoding='utf-8')
                tree = Tree(text)
                panel = tree.by_id(panel_id)
                self.assertIn('ngis-workspace-panel', panel['attrs']['class'])
                self.assertIs(tree.by_id(body_id)['parent'], panel, 'Only the middle region scrolls')
                classes = [n['attrs'].get('class', '').split() for n in tree.children(panel)]
                self.assertEqual(sum('ngis-modal-panel__head' in c for c in classes), 1)
                self.assertEqual(sum('ngis-modal-panel__foot' in c for c in classes), 1)
                self.assertIn('NGIS_PANEL.open(', text)
                self.assertIn('NGIS_PANEL.close(', text)

    def test_editor_navigation_has_shared_responsive_controls(self):
        for filename in ['teacher-submissions.html', 'teacher-reports.html']:
            tree = Tree((ROOT / 'pages/teacher' / filename).read_text(encoding='utf-8'))
            controls = [n for n in tree.nodes if n['tag'] == 'button']
            back = [n for n in controls if 'ngis-panel-back' in n['attrs'].get('class', '').split()]
            close = [n for n in controls if 'ngis-panel-close' in n['attrs'].get('class', '').split()]
            self.assertEqual(len(back), 1, filename)
            self.assertEqual(len(close), 1, filename)
            self.assertIn('Back to ', back[0]['attrs']['aria-label'])
        css = (ROOT / 'assets/css/modal-foundation.css').read_text(encoding='utf-8')
        self.assertIn('@media (max-width: 1024px)', css)
        self.assertIn('.ngis-workspace-panel .ngis-panel-close { display: none !important; }', css)

    def test_report_metadata_keeps_internal_keys_out_of_visible_text(self):
        text = (ROOT / 'pages/teacher/teacher-reports.html').read_text(encoding='utf-8')
        self.assertNotIn("metaEl.textContent = r.id", text)
        self.assertIn("fd.append('studentId', r.id)", text, 'Database identity is preserved')

    def test_report_upload_does_not_invent_progress(self):
        text = (ROOT / 'pages/teacher/teacher-reports.html').read_text(encoding='utf-8')
        self.assertIn("setProgress(null, 'Uploading report...')", text)
        self.assertNotIn('setProgress(70,', text)
        self.assertNotIn('setProgress(35,', text)

    def test_search_has_one_geometry_owner(self):
        shared = (ROOT / 'assets/css/ngis-search.css').read_text(encoding='utf-8')
        cleanup = (ROOT / 'assets/css/ui-cleanup.css').read_text(encoding='utf-8')
        self.assertNotIn('2026-12 SPEC LOCK', shared)
        self.assertNotIn('Standardized Search Bar Architecture', cleanup)
        self.assertIn('--ngis-search-height: 44px', shared)
        self.assertIn('--ngis-search-radius: 8px', shared)
        self.assertIn('font-family: inherit', shared)


if __name__ == '__main__':
    unittest.main()
