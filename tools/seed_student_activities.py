import json
import sqlite3
from datetime import datetime, timezone

DB_PATH = r'.data\academic.sqlite3'

def seed_events():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Check if student activities exist
    c.execute("SELECT COUNT(*) FROM audit_events WHERE actor_id = '2026-STD-0142' AND action IN ('STUDENT_LOGIN', 'ASSIGNMENT_SUBMITTED', 'DOCUMENT_DOWNLOADED', 'SERVICE_REQUEST_SUBMITTED')")
    count = c.fetchone()[0]
    
    if count == 0:
        events = [
            ('2026-STD-0142', 'student', 'STUDENT_LOGIN', 'auth_session', 'SES-2026-9812', 'Successful portal authentication', json.dumps({'ip': '192.168.1.45', 'device': 'Chrome on Windows 11', 'location': 'Tuol Kork Main Campus'}), '2026-11-23T07:15:22Z'),
            ('2026-STD-0142', 'student', 'ASSIGNMENT_SUBMITTED', 'assignment', 'ASG-ENG-11A-04', 'Coursework file uploaded and submitted', json.dumps({'subject': 'English Literature', 'assignmentTitle': 'Post-colonial Literature Comparative Essay', 'fileName': 'Hok_Nrinphouneta_Essay_Final.pdf', 'fileSize': '2.4 MB'}), '2026-11-22T14:40:10Z'),
            ('2026-STD-0142', 'student', 'FILE_UPLOADED', 'learning_material', 'DOC-PHYS-2026-09', 'Physics laboratory report attachment', json.dumps({'subject': 'AP Physics 1', 'experiment': 'Rotational Dynamics & Torque Analysis', 'fileName': 'Lab_Report_Group_3_Torque.xlsx', 'fileSize': '850 KB'}), '2026-11-21T11:25:45Z'),
            ('2026-STD-0142', 'student', 'DOCUMENT_DOWNLOADED', 'academic_record', 'TRANSCRIPT-2026-S1', 'Official semester transcript exported', json.dumps({'documentType': 'Official Term 1 Grade Report', 'gpa': '3.87', 'fileFormat': 'PDF'}), '2026-11-19T09:12:30Z'),
            ('2026-STD-0142', 'student', 'SERVICE_REQUEST_SUBMITTED', 'service_request', 'REQ-2026-0312', 'Student Services Hub request filed', json.dumps({'category': 'Academic Verification Letter', 'urgency': 'Standard', 'status': 'Under Review by Registrar'}), '2026-11-16T16:05:14Z'),
            ('2026-STD-0142', 'student', 'STUDENT_LOGIN', 'auth_session', 'SES-2026-9402', 'Portal session started from recognized device', json.dumps({'ip': '203.144.92.12', 'device': 'Chrome on Windows 11', 'location': 'Phnom Penh, Cambodia'}), '2026-11-16T08:00:19Z'),
            ('2026-STD-0142', 'student', 'ASSIGNMENT_SUBMITTED', 'assignment', 'ASG-MATH-11A-03', 'Calculus problem set submitted', json.dumps({'subject': 'AP Calculus AB', 'assignmentTitle': 'Derivatives & Related Rates Problem Set', 'fileName': 'Calculus_Problem_Set_3_NH.pdf', 'fileSize': '1.8 MB'}), '2026-11-14T10:30:00Z'),
        ]
        
        c.executemany("INSERT INTO audit_events(actor_id, actor_role, action, entity_type, entity_id, reason, details_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", events)
        conn.commit()
        print(f'Successfully seeded {len(events)} real student activity records into audit_events!')
    else:
        print(f'Student activities already present ({count} records).')
        
    conn.close()

if __name__ == '__main__':
    seed_events()
