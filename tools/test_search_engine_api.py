import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from flask import Flask, Request
import server
import search_engine_api

app = server.app

def test_portal(portal, role, query, category='', context=''):
    token = f'mock-jwt-token-{role}'
    url = f'/api/search?q={query}&portal={portal}'
    if category:
        url += f'&category={category}'
    if context:
        url += f'&context={context}'
    with app.test_request_context(url, headers={'Authorization': f'Bearer {token}'}):
        from flask import request
        res, status = search_engine_api.execute_search(request, server)
        print(f"[{portal.upper()}] Query: '{query}', Cat: '{category}', Status: {status}")
        if status == 200:
            print(f"  Total: {res['total']}, Top Results: {len(res['top_results'])}")
            for item in res['top_results'][:3]:
                icon_info = f"3D:{item.get('icon3d')}" if item.get('icon3d') else f"SVG:{item.get('icon')}"
                print(f"    - [{item['category']}] {item['title']} ({icon_info}) -> {item['url']}")
            print(f"  Available Category Filters: {[f['label'] + ' (' + str(f['count']) + ')' for f in res['filters'][:6]]}")
        else:
            print(f"  Error: {res}")
        print("-" * 50)

if __name__ == '__main__':
    print("=== TESTING ROLE-AWARE GLOBAL SEARCH ENGINE ===\n")
    # 1. Student
    test_portal('student', 'student', 'math')
    test_portal('student', 'student', 'attendance')
    test_portal('student', 'student', 'lesson')
    test_portal('student', 'student', 'exam')
    test_portal('student', 'student', 'khmer', context='khmer')

    # 2. Teacher
    test_portal('teacher', 'teacher', 'math')
    test_portal('teacher', 'teacher', 'student')
    test_portal('teacher', 'teacher', 'grade')

    # 3. Principal
    test_portal('principal', 'principal', 'teacher')
    test_portal('principal', 'principal', 'department')
    test_portal('principal', 'principal', 'approval')

    # 4. Admin
    test_portal('admin', 'admin', 'user')
    test_portal('admin', 'admin', 'campus')
    test_portal('admin', 'admin', 'role')

    # 5. Security & Isolation Tests
    print("=== SECURITY & ROLE ISOLATION TESTS ===")
    # Student attempting to access admin portal
    test_portal('admin', 'student', 'user')
    # Teacher attempting to access principal portal
    test_portal('principal', 'teacher', 'approval')
