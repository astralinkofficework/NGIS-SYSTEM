"""Lesson records and private attachments; installed with the existing identity resolver."""
import io
from contextlib import closing
import json
import os
import sqlite3
import threading
import uuid
import zipfile
from datetime import datetime
from flask import request, jsonify, send_file
from werkzeug.utils import secure_filename


def install(app, db, resolve_user, can_class, root, query=None):
    storage = os.path.join(root, '.data', 'lesson_storage')
    os.makedirs(storage, exist_ok=True)
    database = os.path.join(storage, 'lessons.sqlite3')
    guard = threading.RLock()
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS initialized (id INTEGER PRIMARY KEY)')
        if not conn.execute('SELECT 1 FROM initialized').fetchone():
            for item in db.get('lessons', []):
                record = dict(item, views=None)  # Legacy demo counts have no analytics provenance.
                conn.execute('INSERT INTO records VALUES (?, ?)', (record['id'], json.dumps(record)))
            conn.execute('INSERT INTO initialized VALUES (1)')
        db['lessons'] = [json.loads(r[0]) for r in conn.execute('SELECT payload FROM records ORDER BY id DESC')]

    def error(message, status=400):
        return jsonify({'error': {'message': message}}), status

    def class_allowed(user, cls):
        profile = next((p for p in db.get('teachers' if user.get('role') == 'teacher' else 'students', [])
                        if str(p.get('id')) == str(user.get('id'))), {})
        campus = user.get('campus') or profile.get('campus')
        if campus and cls.get('campus') and str(campus).lower() != str(cls['campus']).lower():
            return False
        department = user.get('department')
        if department and cls.get('department') and str(department).lower() != str(cls['department']).lower():
            return False
        if user.get('role') == 'teacher' and query:
            assignments = query("SELECT class_id FROM teacher_assignments WHERE teacher_id=? AND status='active'", (user['id'],))
            if assignments:
                return cls.get('id') in {a['class_id'] for a in assignments}
        # A legacy class name is never permission to cross department boundaries.
        if user.get('role') == 'teacher' and not any(a.get('class_id') == cls.get('id') for a in profile.get('assignments', [])):
            same_name = [c for c in db['classes'] if c.get('name') == cls.get('name')]
            if len(same_name) > 1 and cls.get('id') not in profile.get('classes', []):
                return False
        return user.get('role') in ('admin', 'super_admin', 'principal') or can_class(user, cls.get('id'))

    def subjects_for(user, cls):
        if query:
            rows = query("SELECT DISTINCT s.name FROM teacher_assignments ta JOIN subjects s ON s.id=ta.subject_id WHERE ta.teacher_id=? AND ta.class_id=? AND ta.status='active'", (user['id'], cls['id']))
            if rows:
                return [r['name'] for r in rows]
        teacher = next((t for t in db['teachers'] if t['id'] == user['id']), {})
        return teacher.get('subjects', [])

    def allowed(user, lesson, write=False):
        if not user:
            return False
        role = user.get('role')
        cls = next((c for c in db['classes'] if c['id'] == lesson.get('classId')), {})
        if role != 'student' and not class_allowed(user, cls):
            return False
        # Campus/department restrictions apply in addition to ownership/class assignment.
        for field in ('campus', 'department'):
            scope = user.get(field)
            value = lesson.get(field) or cls.get(field)
            if scope and value and str(scope).lower() != str(value).lower():
                return False
        if role in ('admin', 'principal', 'super_admin'):
            return True
        if role == 'teacher':
            return can_class(user, lesson.get('classId')) and (not write or lesson.get('teacher_id') == user['id'])
        if write or role != 'student' or lesson.get('status') != 'published':
            return False
        student = next((s for s in db['students'] if str(s['id']) == str(user['id'])), {})
        if student.get('campus') and cls.get('campus') and str(student['campus']).lower() != str(cls['campus']).lower():
            return False
        if query:
            enrollments = query("SELECT class_id FROM enrollments WHERE student_id=? AND status='active'", (user['id'],))
            if enrollments:
                return cls.get('id') in {e['class_id'] for e in enrollments}
        code = cls.get('name', '').replace('Grade ', '')
        if len([c for c in db['classes'] if c.get('name') == cls.get('name')]) > 1:
            return any(e.get('class_id') == cls.get('id') or e.get('classId') == cls.get('id') for e in student.get('enrollments', []))
        return bool(code and (student.get('class') == code or any(e.get('class') == code for e in student.get('enrollments', []))))

    def persist(record=None, delete_id=None):
        with closing(sqlite3.connect(database)) as conn, conn:
            if delete_id is not None:
                conn.execute('DELETE FROM records WHERE id=?', (delete_id,))
            else:
                conn.execute('INSERT OR REPLACE INTO records VALUES (?, ?)', (record['id'], json.dumps(record)))

    def public(record):
        result = dict(record)
        result['files'] = [{k: v for k, v in f.items() if k != 'stored'} for f in record.get('files', [])]
        return result

    def validate_content(content, ext):
        if ext == 'pdf':
            return content.startswith(b'%PDF-')
        if ext in ('doc', 'ppt', 'xls'):
            return content.startswith(bytes.fromhex('D0CF11E0A1B11AE1'))
        if ext in ('mp4', 'mov'):
            return content[4:8] == b'ftyp'
        if ext == 'webm':
            return content.startswith(bytes.fromhex('1A45DFA3'))
        if ext == 'png':
            return content.startswith(b'\x89PNG\r\n\x1a\n')
        if ext in ('jpg', 'jpeg'):
            return content.startswith(b'\xff\xd8\xff')
        if ext == 'gif':
            return content.startswith((b'GIF87a', b'GIF89a'))
        if ext == 'webp':
            return content.startswith(b'RIFF') and content[8:12] == b'WEBP'
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                names = archive.namelist()
                if len(names) > 10000 or sum(f.file_size for f in archive.infolist()) > 250 * 1024 * 1024:
                    return False
                if any(n.startswith(('/', '\\')) or '..' in n.replace('\\', '/').split('/') for n in names):
                    return False
                prefix = {'docx': 'word/', 'pptx': 'ppt/', 'xlsx': 'xl/'}.get(ext)
                return ext == 'zip' or (prefix and '[Content_Types].xml' in names and any(n.startswith(prefix) for n in names))
        except (zipfile.BadZipFile, ValueError):
            return False

    def save(user, existing=None):
        if request.content_length and request.content_length > 100 * 1024 * 1024:
            return error('Upload no more than 100MB per lesson.', 413)
        multipart = request.mimetype == 'multipart/form-data'
        data = request.form if multipart else (request.get_json(silent=True) or {})
        title = str(data.get('title', '')).strip()
        class_id = data.get('classId')
        subject = str(data.get('subjectId', '')).strip()
        fmt = data.get('fileType')
        if not title or len(title) > 200 or not subject or fmt not in ('pdf', 'deck', 'doc', 'video', 'image'):
            return error('Enter a lesson title, class, subject and file type.')
        cls = next((c for c in db['classes'] if c['id'] == class_id), None)
        if not cls or not class_allowed(user, cls):
            return error('Choose a class assigned to your account.', 403)
        teacher = next((t for t in db['teachers'] if t['id'] == user['id']), {})
        subjects = subjects_for(user, cls)
        if user['role'] == 'teacher' and subjects and subject not in subjects:
            return error('Choose a subject assigned to your account.', 403)
        try:
            kept = json.loads(data.get('keepFiles', '[]')) if multipart else data.get('keepFiles', [])
        except (ValueError, TypeError):
            return error('The attachment selection is invalid. Reopen the lesson.')
        old_files = (existing or {}).get('files', [])
        if not isinstance(kept, list) or any(k not in [f['id'] for f in old_files] for k in kept):
            return error('The attachment selection is invalid. Reopen the lesson.')
        files = [f for f in old_files if f['id'] in kept]
        uploads = request.files.getlist('files') if multipart else []
        if not files and not uploads:
            return error('Attach at least one file. Files must be uploaded, not just named.')
        if len(files) + len(uploads) > 20:
            return error('Attach no more than 20 files per lesson.')
        validated = []
        for upload in uploads:
            name = secure_filename(upload.filename or '')
            ext = name.rsplit('.', 1)[-1].lower()
            if ext not in ('pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'zip', 'mp4', 'mov', 'webm', 'png', 'jpg', 'jpeg', 'gif', 'webp'):
                return error('Choose a supported document, archive or video file.')
            content = upload.stream.read(50 * 1024 * 1024 + 1)
            if not content or len(content) > 50 * 1024 * 1024 or not validate_content(content, ext):
                return error('A file is empty, exceeds 50MB, or does not match its file type. Replace it and retry.')
            validated.append((name, ext, content))
        record = dict(existing or {})
        record.update(title=title, classId=class_id, class_name=cls['name'], subjectId=subject,
                      subject_name=subject, fileType=fmt, department=cls.get('department', teacher.get('department', '')),
                      campus=cls.get('campus', teacher.get('campus', '')),
                      description=str(data.get('description', (existing or {}).get('description', '')))[:4000])
        if not existing:
            record.update(id=int(uuid.uuid4().int % (2**52)), teacher_id=user['id'],
                          teacher_name=user.get('name') or (user.get('firstName', '') + ' ' + user.get('lastName', '')).strip(),
                          date=datetime.now().isoformat(), status='published', views=0)
        created_paths = []
        try:
            for name, ext, content in validated:
                fid = uuid.uuid4().hex
                stored = fid + '.' + ext
                path = os.path.join(storage, stored)
                created_paths.append(path)
                with open(path, 'wb') as handle:
                    handle.write(content)
                files.append({'id': fid, 'name': name, 'size': len(content), 'stored': stored,
                              'url': '/api/lessons/{}/files/{}'.format(record['id'], fid)})
            record['files'] = files
            record['fileName'] = files[0]['name']
            record['fileUrl'] = files[0]['url']
            persist(record)
        except Exception:
            for path in created_paths:
                if os.path.exists(path):
                    os.remove(path)
            return error('The lesson could not be saved. Your files are still selected; retry.', 500)
        for f in old_files:
            if f['id'] not in kept:
                path = os.path.join(storage, f['stored'])
                if os.path.exists(path):
                    os.remove(path)
        if existing:
            existing.clear()
            existing.update(record)
        else:
            db['lessons'].insert(0, record)
        return jsonify({'data': public(record)}), (200 if existing else 201)

    @app.get('/api/lessons/context')
    def lesson_context():
        user = resolve_user()
        if not user or user.get('role') not in ('teacher', 'admin', 'super_admin'):
            return error('Sign in with an account that can manage lessons.', 403)
        classes = [dict(c, subjects=subjects_for(user, c)) for c in db['classes'] if class_allowed(user, c)]
        teacher = next((t for t in db['teachers'] if t['id'] == user['id']), {})
        return jsonify({'data': {'classes': classes, 'subjects': teacher.get('subjects', [])}})

    @app.route('/api/lessons', methods=['GET', 'POST'])
    def lessons_collection():
        user = resolve_user()
        if not user:
            return error('Sign in to access learning materials.', 401)
        if request.method == 'POST':
            if user['role'] not in ('teacher', 'admin', 'super_admin'):
                return error('Your account cannot upload lessons.', 403)
            with guard:
                return save(user)
        items = [public(l) for l in db['lessons'] if allowed(user, l)]
        for param, key in [('classId', 'classId'), ('teacherId', 'teacher_id'), ('department', 'department')]:
            value = request.args.get(param)
            if value and value != 'all':
                items = [l for l in items if str(l.get(key, '')).lower() == value.lower()]
        query = request.args.get('q', '').lower()
        if query:
            items = [l for l in items if query in (l.get('title', '') + ' ' + l.get('description', '')).lower()]
        return jsonify({'data': items, 'meta': {'total': len(items)}})

    @app.route('/api/lessons/<int:lesson_id>', methods=['GET', 'PUT', 'DELETE'])
    def lesson_item(lesson_id):
        user = resolve_user()
        if not user:
            return error('Sign in to access learning materials.', 401)
        with guard:
            record = next((l for l in db['lessons'] if l['id'] == lesson_id), None)
            if not record or not allowed(user, record, request.method != 'GET'):
                return error('This lesson is unavailable for your account.', 404)
            if request.method == 'GET':
                return jsonify({'data': public(record)})
            if request.method == 'PUT':
                return save(user, record)
            persist(delete_id=lesson_id)
            db['lessons'].remove(record)
            for f in record.get('files', []):
                path = os.path.join(storage, f['stored'])
                if os.path.exists(path):
                    os.remove(path)
            return jsonify({'data': {'id': lesson_id}})

    @app.get('/api/lessons/<int:lesson_id>/files/<file_id>')
    def lesson_file(lesson_id, file_id):
        user = resolve_user()
        if not user:
            return error('Sign in to open this file.', 401)
        with guard:
            record = next((l for l in db['lessons'] if l['id'] == lesson_id), None)
            if not record or not allowed(user, record):
                return error('This file is unavailable for your account.', 404)
            attachment = next((f for f in record.get('files', []) if f['id'] == file_id), None)
            if not attachment:
                return error('This file is no longer available.', 404)
            if user['role'] == 'student':
                record['views'] = (record.get('views') or 0) + 1
                persist(record)
            response = send_file(os.path.join(storage, attachment['stored']), download_name=attachment['name'],
                                 as_attachment=request.args.get('download') == '1')
            response.headers['Cache-Control'] = 'private, no-store'
            return response
