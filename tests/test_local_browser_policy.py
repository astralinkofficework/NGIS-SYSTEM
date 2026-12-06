"""Test request decisions without opening a network connection."""
from types import SimpleNamespace
import unittest
from local_browser_policy import handle_local_route,CSP

class LocalBrowserPolicyTests(unittest.TestCase):
 def route(self,url,method='GET',kind='script'):
  actions=[]
  route=SimpleNamespace(request=SimpleNamespace(url=url,method=method,resource_type=kind),
    abort=lambda *args:actions.append(('abort',args)),continue_=lambda:actions.append(('continue',)),
    fetch=lambda **kw:SimpleNamespace(headers={}),fulfill=lambda **kw:actions.append(('fulfill',kw)))
  return route,actions
 def test_external_script_or_telemetry_is_blocked_before_fetch(self):
  for url in ('https://example.visualstudio.com/telemetry','https://cdn.tailwindcss.com/','https://fonts.googleapis.com/css2'):
   route,actions=self.route(url);blocked=set();handle_local_route(route,'http://127.0.0.1:3000',blocked)
   self.assertEqual(actions[0][0],'abort');self.assertEqual(len(actions),1);self.assertTrue(blocked)
 def test_local_document_receives_browser_enforced_csp(self):
  route,actions=self.route('http://127.0.0.1:3000/pages/student/student.html',kind='document')
  handle_local_route(route,'http://127.0.0.1:3000',set())
  self.assertEqual(actions[0][1]['headers']['content-security-policy'],CSP)
 def test_local_reads_allowed_and_writes_never_submitted(self):
  for method,expected in (('GET','continue'),('POST','fulfill'),('PUT','fulfill'),('DELETE','fulfill')):
   route,actions=self.route('http://127.0.0.1:3000/api/students',method=method)
   handle_local_route(route,'http://127.0.0.1:3000',set());self.assertEqual(actions[0][0],expected)
if __name__=='__main__':unittest.main()
