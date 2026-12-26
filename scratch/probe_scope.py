import json
import urllib.request
import urllib.error

BASE = 'http://127.0.0.1:3000'


def get(path, token):
    req = urllib.request.Request(BASE + path, headers={'Authorization': 'Bearer ' + token})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.load(resp)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


for token in ['mock-jwt-token-teacher', 'mock-jwt-token-principal', 'mock-jwt-token-student']:
    status, body = get('/api/sis/students/DMO-STD-0107', token)
    print('==', token, status)
    if status == 200:
        data = body['data']
        print(' id:', data['student']['id'], '| role:', data['permissions']['role'],
              '| gpa:', data['student']['gpa'], '| main:', data['student']['main_class'])
        print(' medical:', bool(data.get('medical')), '| guardians:', len(data.get('guardians') or []),
              '| audit:', len(data.get('audit_logs') or []))
        print(' restrictions:', data['restrictions'])
    else:
        print(' error:', body)