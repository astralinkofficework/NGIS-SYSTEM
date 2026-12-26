import json,urllib.request
def get(u):
    req=urllib.request.Request(u,headers={'Authorization':'Bearer mock-jwt-token-principal'})
    return json.load(urllib.request.urlopen(req))['data']
t=get('http://127.0.0.1:3000/api/principal/roster/teachers')
n=[r for r in t if (r.get('pendingGradeRecords') or 0)>0]
print('teachers with pending', len(n), 'sum', sum(r['pendingGradeRecords'] for r in n))
for r in n[:15]: print(' ', r['name'], r['pendingGradeRecords'], r['publishedGradeRecords'])
print('sum published', sum((r.get('publishedGradeRecords') or 0) for r in t))
