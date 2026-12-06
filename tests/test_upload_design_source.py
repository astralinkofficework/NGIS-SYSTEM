"""Frontend candidate boundaries and demo asset integrity."""
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]


class UploadDesignSourceTests(unittest.TestCase):
    def test_candidate_is_isolated_from_portals(self):
        for path in (ROOT/'pages').rglob('*.html'):
            self.assertNotIn('upload-feedback-design',path.read_text(encoding='utf-8'),str(path))
        for name in ['layout.js','ngis-router.js']:
            self.assertNotIn('upload-feedback-design',(ROOT/'assets/js'/name).read_text(encoding='utf-8'))

    def test_preview_needs_no_files_or_requests(self):
        source=(ROOT/'assets/js/upload-feedback-design.js').read_text(encoding='utf-8')
        self.assertNotRegex(source,r'\bfetch\s*\(|XMLHttpRequest|new FormData|new File\b|localStorage|sessionStorage')
        html=(ROOT/'docs/ui-previews/upload-feedback.html').read_text(encoding='utf-8')
        self.assertNotRegex(html,r'type=["\']file')
        self.assertIn('Frontend only',html)

    def test_all_local_assets_exist(self):
        path=ROOT/'docs/ui-previews/upload-feedback.html'
        for ref in re.findall(r'(?:src|href)="([^"#]+)"',path.read_text(encoding='utf-8')):
            self.assertTrue((path.parent/ref).is_file(),ref)

    def test_card_has_one_responsive_architecture(self):
        css=(ROOT/'assets/css/upload-feedback-design.css').read_text(encoding='utf-8')
        self.assertIn('width: min(400px, 100%)',css)
        self.assertIn('padding: 16px',css)
        self.assertIn('overflow-wrap: anywhere',css)
        self.assertIn('prefers-reduced-motion',css)
        self.assertNotRegex(css,r'font-weight:\s*[6789]00')

    def test_standalone_artifact_has_no_asset_requests(self):
        source=(ROOT/'docs/ui-previews/upload-feedback-standalone.html').read_text(encoding='utf-8')
        self.assertNotRegex(source,r'<script\s+src=|<link\s+rel="stylesheet"')
        self.assertIn('NGIS_UPLOAD_DESIGN',source)


if __name__=='__main__':unittest.main()
