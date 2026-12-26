import json,urllib.request
def get(u):
    req=urllib.request.Request(u,headers={'Authorization':'Bearer mock-jwt-token-principal'})
    return json.load(urllib.request.urlopen(req))['data']
d=get('http://127.0.0.1:3000/api/principal/roster/students')
vals=[(r.get('gpaLive') if (r.get('gpaLive') or 0)>0 else (r.get('gpa') or 0)) for r in d]
vals=[v for v in vals if v>0]
print('combined n',len(vals),'avg',sum(vals)/len(vals))
live=[r['gpaLive'] for r in d if (r.get('gpaLive') or 0)>0]
print('live avg',sum(live)/len(live), len(live))
g=[r['gpa'] for r in d if (r.get('gpa') or 0)>0]
print('gpa avg',sum(g)/len(g), len(g))
# sample rows
for r in d[:5]:
    print(r['name'], r.get('class'), r.get('grade'), r.get('gpaLive'), r.get('gpa'), r.get('advisor'), r.get('status'), r.get('openRequests'), r.get('campus'))
