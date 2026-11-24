import urllib.request
import urllib.error

BASE = 'http://127.0.0.1:3000'

try:
    req = urllib.request.Request(f'{BASE}/api/student/profile/activity-logs?student_id=2026-STD-0142')
    with urllib.request.urlopen(req) as resp:
        print(resp.read().decode('utf-8'))
except urllib.error.HTTPError as e:
    print('HTTPError code:', e.code)
    print('Error body:', e.read().decode('utf-8'))
