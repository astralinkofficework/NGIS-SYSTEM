import urllib.request
import json

def test_search(role, q, cat=''):
    token = f'mock-jwt-token-{role}'
    url = f'http://127.0.0.1:3000/api/search?q={q}&portal={role}'
    if cat:
        url += f'&category={cat}'
    req = urllib.request.Request(url, headers={'Authorization': f'Bearer {token}'})
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode())
            print(f'Role: {role}, q: "{q}", Total: {data.get("total")}, Categories: {[c["name"] for c in data.get("categories", [])]}')
            for c in data.get('categories', []):
                for item in c['items']:
                    print(f'  [{c["name"]}] {item["title"]} -> {item["url"]}')
    except Exception as e:
        print(f'Error for {role}:', e)

if __name__ == '__main__':
    test_search('student', 'math')
    test_search('student', 'attendance')
    test_search('teacher', 'grade')
    test_search('principal', 'teacher')
    test_search('admin', 'user')
