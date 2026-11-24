import sqlite3

conn = sqlite3.connect(r'.data\academic.sqlite3')
c = conn.cursor()
c.execute("SELECT * FROM audit_events WHERE actor_id LIKE '%STD%' OR entity_id LIKE '%STD%' OR actor_role='student'")
rows = c.fetchall()
print('Student audit events count:', len(rows))
for r in rows:
    print(r)
conn.close()
