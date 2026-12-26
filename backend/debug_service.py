import sys
sys.path.insert(0, 'backend')
import server
from backend import staff_service

client = server.app.test_client()
headers = {'Authorization': 'Bearer mock-jwt-token-admin'}

resp = client.post(
    '/api/staff/staff',
    json={'first_name': 'Jane', 'last_name': 'Doe', 'staff_email': 'jane.debug@ngis.edu.kh', 'position': 'Teacher'},
    headers=headers,
    content_type='application/json',
)
print(f'Status: {resp.status_code}')
print(f'Body: {resp.get_data(as_text=True)}')
