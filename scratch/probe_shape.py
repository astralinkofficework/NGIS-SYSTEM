import json
import urllib.request

BASE = 'http://127.0.0.1:3000'
TOKEN = 'mock-jwt-token-admin'
SID = 'DMO-STD-0107'


def get(path):
    req = urllib.request.Request(BASE + path, headers={'Authorization': 'Bearer ' + TOKEN})
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


body = get('/api/sis/students/' + SID)
data = body['data']
print('top-level:', sorted(data.keys()))
for key in ('guardians', 'emergency_contacts', 'transportation', 'medical', 'documents', 'activities', 'change_requests', 'audit_logs', 'academic', 'account'):
    value = data.get(key)
    print(f'{key}: type={type(value).__name__} len={len(value) if hasattr(value, "__len__") else "-"}')
print('academic keys:', sorted((data.get('academic') or {}).keys()))
print('doc sample:', json.dumps((data.get('documents') or [])[:1], ensure_ascii=False)[:800])
print('guardian sample:', json.dumps((data.get('guardians') or [])[:1], ensure_ascii=False)[:600])
print('student keys:', sorted((data.get('student') or {}).keys()))
print('personal keys:', len((data.get('personal') or {})))