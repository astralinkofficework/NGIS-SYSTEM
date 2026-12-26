import sqlite3
from pathlib import Path
from staff_store import _conn_factory, apply_schema, new_key, now_iso, norm

db_path = Path('../.data/academic.sqlite3')
conn_factory = _conn_factory(db_path)
conn = conn_factory()
apply_schema(conn)

# Test insert directly
staff_id = new_key('STF')
print(f'Generated staff_id: {staff_id}')

# Insert into staff_profiles
columns = ['staff_id', 'title', 'first_name', 'last_name', 'full_name', 'position', 'department', 'campus', 'employment_status', 'created_at', 'updated_at', 'created_by', 'updated_by', 'version']
values = [staff_id, '', 'Jane', 'Doe', 'Jane Doe', 'Teacher', 'Mathematics', 'Tuol Kork', 'active', now_iso(), now_iso(), 'admin', 'admin', 1]
placeholders = ', '.join('?' for _ in columns)
conn.execute(f'INSERT INTO staff_profiles ({", ".join(columns)}) VALUES ({placeholders})', values)
print('Inserted into staff_profiles')

# Verify it's there
row = conn.execute('SELECT staff_id FROM staff_profiles WHERE staff_id=?', (staff_id,)).fetchone()
print(f'Row found: {dict(row) if row else None}')

# Now try to insert into staff_audit_log
try:
    conn.execute(
        'INSERT INTO staff_audit_log (audit_id, staff_id, actor_id, actor_name, actor_role, action, details, created_at) VALUES (?,?,?,?,?,?,?,?)',
        (new_key('AUD'), staff_id, 'admin', 'Admin User', 'superadmin', 'CREATE', 'Test', now_iso())
    )
    print('Inserted into staff_audit_log - SUCCESS')
except Exception as e:
    print(f'FK constraint failed: {e}')

conn.close()
