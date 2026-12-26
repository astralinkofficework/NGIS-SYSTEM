import json,urllib.request
from collections import Counter
def get(u):
    req=urllib.request.Request(u,headers={'Authorization':'Bearer mock-jwt-token-principal'})
    return json.load(urllib.request.urlopen(req))['data']
d=get('http://127.0.0.1:3000/api/principal/roster/students')
print(Counter(r.get('class') for r in d))
print(Counter((r.get('mainClass') or {}).get('className') for r in d))
print('gpa>0', len([r for r in d if (r.get('gpaLive') or 0)>0]), sum((r.get('gpaLive') or 0) for r in d if (r.get('gpaLive') or 0)>0))
print('gpa field avg', sum((r.get('gpa') or 0) for r in d)/len(d))
print('gpa field >0 count', len([r for r in d if (r.get('gpa') or 0)>0]))
print('advisors', len(set(r.get('advisor') for r in d if r.get('advisor'))))
print('openRequests dist', Counter(r.get('openRequests') for r in d))
t=get('http://127.0.0.1:3000/api/principal/roster/teachers')
print('t dept norm', Counter((r.get('department') or '').replace(' Department','').strip() for r in t))
print('t classes count', Counter(len(r.get('classes') or []) for r in t))
print('t classes sample', [ (r['name'], r.get('classes'), r.get('classesAssigned'), r.get('subjects')) for r in t[:6]])
print('t subjects', Counter(tuple(r.get('subjects') or []) for r in t).most_common(12))
