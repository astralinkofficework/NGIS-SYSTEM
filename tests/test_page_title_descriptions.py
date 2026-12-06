"""Global title source checks with explicit preservation of meaningful content."""
import json
from pathlib import Path
import sys,tempfile,unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from audit_page_headers import scan,decision

class TitleDescriptionTests(unittest.TestCase):
 def test_all_discovered_portal_sources_have_no_generic_title_description(self):
  remaining=[]
  for path in [ROOT/'PAGE_TEMPLATE.html',*(ROOT/'pages').rglob('*.html')]:
   remaining += [row for row in scan(path) if decision(row)=='remove_description']
  self.assertEqual([(r['file'],r['line'],r['text']) for r in remaining],[])

 def test_date_context_record_reference_article_and_error_content_survive(self):
  examples={
   'pages/teacher/teacher-roster.html':'id="rosterAcademicYearContext" data-ngis-header-context',
   'pages/shared/calendar.html':'Academic Year 2025',
   'pages/admin/admin-services.html':'id="revIntakeRef"',
   'pages/shared/announcements.html':'id="artSubtitle"',
   'pages/shared/access-denied.html':'id="errorDesc"',
   'pages/shared/lesson-details.html':'id="ldContent"',
   'pages/student/student.html':'data-ngis-student-classes="self"',
  }
  for path,marker in examples.items():self.assertIn(marker,(ROOT/path).read_text(encoding='utf-8'),path)

 def test_profile_consumers_have_one_mount_and_reports_keep_live_class_binding(self):
  for path in (ROOT/'pages').rglob('*.html'):
   self.assertLessEqual(path.read_text(encoding='utf-8').count('id="profilesRoot"'),1,str(path))
  reports=(ROOT/'pages/student/js/student-reports.js').read_text(encoding='utf-8')
  self.assertIn("esc(state.student && state.student.id || 'self')",reports)

 def test_shared_builders_cannot_render_generic_description(self):
  for path,marker in [
   ('assets/js/hero.js','<p class="hero-greeting"'),
   ('pages/student/js/hero.js','<p class="hero-greeting"'),
   ('assets/js/exams-simple.js','<p class="exw-page-sub"'),
   ('assets/js/ngis-student-workspace.js','<p class="smx-sub"'),
   ('assets/js/hero.js','<p class="ngis-compact-header-subtitle"'),
  ]:self.assertNotIn(marker,(ROOT/path).read_text(encoding='utf-8'),path)
  self.assertNotIn("document.querySelector('.hero-greeting')",(ROOT/'assets/js/dashboard-cms-client.js').read_text(encoding='utf-8'))
  self.assertNotIn("#twHeroSub",(ROOT/'pages/teacher/js/teacher-dashboard.js').read_text(encoding='utf-8'))

 def test_manifest_changes_are_confined_to_title_paragraphs(self):
  report=json.loads((ROOT/'docs/audit/title-description-removal.json').read_text(encoding='utf-8'))
  self.assertGreater(report['pages_scanned'],100)
  for row in report['changes']:
   self.assertTrue(row['markup'].startswith(('<p','<div','<span')))
   self.assertNotIn('<h1',row['markup'])
   self.assertNotIn('<button',row['markup'])
   self.assertNotIn('<input',row['markup'])
   self.assertTrue(row['file']=='PAGE_TEMPLATE.html' or row['file'].startswith('pages/'))

 def test_form_and_article_descriptions_are_not_candidates(self):
  path=ROOT/'scratch/header-audit-fixture.html'
  path.write_text('<main><h1>Page title</h1><p>Generic intro</p><form><h1>Form</h1><p class="page-subtitle">Required instructions</p></form><article><h1>Article</h1><p class="page-subtitle">Article summary</p></article></main>',encoding='utf-8')
  try:self.assertEqual([r['text'] for r in scan(path)],['Generic intro'])
  finally:path.unlink()

if __name__=='__main__':unittest.main()
