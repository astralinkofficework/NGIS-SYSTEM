"""Apply the reviewed shared-view extraction and authentication wiring."""
import json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def write(path,text):
 (ROOT/path).write_text(text,encoding='utf-8')
def replace(path,old,new,count=1):
 p=ROOT/path;s=p.read_text(encoding='utf-8-sig');assert s.count(old)==count,(path,old,s.count(old));write(path,s.replace(old,new))
student=ROOT/'pages/student/student-lost-found.html'
source=student.read_text(encoding='utf-8-sig')
start=source.index('<main class="main">');end=source.index('<!-- NGIS Shared Navigation & Hero Configuration -->')
markup=source[start:end].strip()
script='''/* Canonical Lost & Found view: identical catalog, details and upload form in
   Student and Teacher portals. Role changes only the surrounding page header. */
(function () {
  'use strict';
  var mount = document.querySelector('[data-ngis-lost-found-view]');
  if (!mount) return;
  var template = document.createElement('template');
  template.innerHTML = MARKUP;
  if (document.body.dataset.role === 'teacher') {
    var header = template.content.querySelector('#heroBanner');
    header.outerHTML = '<div class="tp-page-header"><div class="tp-page-heading"><div class="tp-title-row"><span class="tp-title-icon" data-ngis-icon="lostFound" aria-hidden="true"></span><h1 class="tp-page-title">Campus Lost &amp; Found</h1></div></div></div>';
  }
  template.content.querySelectorAll('input, select, textarea').forEach(function (field) {
    field.setAttribute('data-tp-control-skip', 'true');
  });
  mount.replaceWith(template.content);
})();
'''.replace('MARKUP',json.dumps(markup,ensure_ascii=False))
write('assets/js/lost-found-view.js',script)
write('pages/student/student-lost-found.html',source[:start]+'<div data-ngis-lost-found-view></div>\n<script src="../../assets/js/lost-found-view.js"></script>\n\n'+source[end:])
for name in ('teacher-services','teacher-lost-found'):
 p=ROOT/f'pages/teacher/{name}.html'
 (ROOT/f'scratch/{name}-before-removal.html').write_bytes(p.read_bytes())
teacher='''<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#FFFFFF">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<title>NGIS - Campus Lost &amp; Found | Teacher Portal</title>
<link rel="stylesheet" href="../../assets/css/design-system.css">
<link rel="stylesheet" href="../../assets/css/app.css?v=3.0">
<link rel="stylesheet" href="../../assets/css/hero.css">
<link rel="stylesheet" href="../../assets/css/ui-states.css">
<link rel="stylesheet" href="../../assets/css/action-icons.css?v=1.13.2">
<link rel="stylesheet" href="../../assets/css/ui-cleanup.css">
<link rel="stylesheet" href="../student/css/student-lost-found.css?v=1.1">
<script src="../../assets/js/auth.js"></script>
<script src="../../assets/js/protect.js"></script>
<script src="../../assets/js/action-icons.js?v=1.13.2" defer></script>
<script src="../../assets/js/ui-states.js" defer></script>
</head>
<body data-page="teacher" data-role="teacher" class="student-lf-page">
<div data-ngis-lost-found-view></div>
<script src="../../assets/js/lost-found-view.js"></script>
<script>
window.PAGE = {role:'teacher', active:'lost-found'};
window.HERO_CONFIG = {title:'Campus Lost & Found', greeting:'', showHeroBody:false};
window.NGISProtect && NGISProtect.require(['teacher']);
document.body.classList.add('ready');
</script>
<script src="../../assets/js/layout.js"></script>
<script src="../student/js/student-lost-found.js?v=1.1"></script>
</body>
</html>
'''
write('pages/teacher/teacher-lost-found.html',teacher)
# Retire only the Teacher-owned shell; all shared endpoints/records are retained.
(ROOT/'pages/teacher/teacher-services.html').unlink()
replace('pages/student/js/student-lost-found.js',"return window.NGISAuth.getToken() || 'mock-jwt-token-student';","return window.NGISAuth.getToken() || '';" )
replace('pages/student/js/student-lost-found.js',"return localStorage.getItem('ngis_token') || 'mock-jwt-token-student';","return localStorage.getItem('ngis_token') || '';" )
replace('pages/student/js/student-lost-found.js',"return 'mock-jwt-token-student';","return '';" )
# Existing consumer pages keep their views/workflows; authenticate their shared API calls.
replace('pages/admin/admin-services.html',"fetch('/api/service-requests', { cache: 'no-store' })","fetch('/api/service-requests', { cache: 'no-store', headers: { Authorization: 'Bearer ' + NGISAuth.getToken() } })")
p='pages/admin/admin-services.html';s=(ROOT/p).read_text(encoding='utf-8-sig')
for method in ('PUT','POST'):
 old="method: '"+method+"',\n          headers: { 'Content-Type': 'application/json' },"
 assert old in s;s=s.replace(old,"method: '"+method+"',\n          headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + NGISAuth.getToken() },",1)
write(p,s)
replace('pages/principal/principal-services.html','fetch("/api/service-requests")','fetch("/api/service-requests", {headers: {Authorization: "Bearer " + NGISAuth.getToken()}})')
replace('pages/principal/principal-services.html','method: "PUT",\n      headers: { "Content-Type": "application/json" },','method: "PUT",\n      headers: { "Content-Type": "application/json", Authorization: "Bearer " + NGISAuth.getToken() },')
print('Teacher shell retired; shared Lost & Found view extracted; existing service clients authenticate.')
