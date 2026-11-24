import urllib.request
import json
import base64

BASE = 'http://127.0.0.1:3000'

def test_avatar():
    # 1x1 png base64
    tiny_png = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
    payload = json.dumps({'avatarBase64': tiny_png}).encode('utf-8')
    
    req = urllib.request.Request(
        f'{BASE}/api/student/profile/avatar?student_id=2026-STD-0142',
        data=payload,
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode('utf-8'))
        print('Upload avatar response:', res)
        assert res.get('success') is True
        uploaded_url = res.get('avatarUrl')
        
    # Delete avatar
    req = urllib.request.Request(
        f'{BASE}/api/student/profile/avatar?student_id=2026-STD-0142',
        method='DELETE'
    )
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode('utf-8'))
        print('Delete avatar response:', res)
        assert res.get('success') is True
        print('Default avatar restored:', res.get('avatarUrl'))

if __name__ == '__main__':
    test_avatar()
