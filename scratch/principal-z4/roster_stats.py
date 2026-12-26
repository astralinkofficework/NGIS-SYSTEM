import json,urllib.request
from collections import Counter
def get(u):
    req=urllib.request.Request(u,headers={'Authorization':'Bearer mock-jwt-token-principal'})
    return json.load(urllib.request.urlopen(req))['data']
d=get('http://127.0.0.1:3000/api/principal/roster/students')
keys=set()
for r in d: keys|=set(r.keys())
print(sorted(keys))
mc=[r for r in d if r.get('mainClass')]
print('with mainClass',len(mc))
if mc: print(json.dumps(mc[0],indent=1)[:1200])
print('with email',len([r for r in d if r.get('email')]))
print('with gpaLive',len([r for r in d if r.get('gpaLive')]))
print(Counter(r.get('status') for r in d))
print(Counter(r.get('grade') for r in d))
print(Counter(r.get('class') for r in d).most_common(8))
print('openRequests sum',sum(r.get('openRequests') or 0 for r in d))
print('gpa avg', sum((r.get('gpaLive') or 0) for r in d)/len(d), sum((r.get('gpa') or 0) for r in d)/len(d))
t=get('http://127.0.0.1:3000/api/principal/roster/teachers')
kt=set()
for r in t: kt|=set(r.keys())
print(sorted(kt))
print(Counter(r.get('department') for r in t))
print(Counter(r.get('status') for r in t))
print('with assignments',len([r for r in t if r.get('assignments')]))
a=[r for r in t if r.get('assignments')]
if a: print(json.dumps(a[0],indent=1)[:1200])
print('classesAssigned', sum(1 for r in t if r.get('classesAssigned')))
print('with classes', len([r for r in t if r.get('classes')]))
c=[r for r in t if r.get('classes')]
if c: print(json.dumps(c[0],indent=1)[:900])
