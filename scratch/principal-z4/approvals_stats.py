import json,urllib.request
from collections import Counter
def get(u):
    req=urllib.request.Request(u,headers={'Authorization':'Bearer mock-jwt-token-principal'})
    return json.load(urllib.request.urlopen(req))
a=get('http://127.0.0.1:3000/api/principal/approvals?status=pending')
print(type(a), list(a.keys()) if isinstance(a,dict) else '')
items=a.get('data',[])
print(len(items), Counter(i.get('type') for i in items))
print(json.dumps(items[0],indent=1)[:800])
t=get('http://127.0.0.1:3000/api/principal/roster/teachers')['data']
print('pendingGradeRecords', sum(r.get('pendingGradeRecords') or 0 for r in t), 'published', sum(r.get('publishedGradeRecords') or 0 for r in t))
s=get('http://127.0.0.1:3000/api/principal/stats')
print(json.dumps(s,indent=1)[:900])
