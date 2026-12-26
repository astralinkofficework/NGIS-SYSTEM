# ── LOST & FOUND (FILE-PERSISTED & SECURE MARKETPLACE) ──

LOST_FOUND_FILE = os.path.join(ROOT, 'data', 'lost_found.json')

UPLOAD_DIR = os.path.join(ROOT, 'assets', 'uploads', 'lostfound')

os.makedirs(UPLOAD_DIR, exist_ok=True)



def load_lost_found_items():

    if not os.path.exists(LOST_FOUND_FILE):

        return []

    try:

        with open(LOST_FOUND_FILE, 'r', encoding='utf-8') as f:

            return json.load(f)

    except Exception as e:

        print(f"Error loading lost_found.json: {e}")

        return []



def save_lost_found_items(items):

    try:

        os.makedirs(os.path.dirname(LOST_FOUND_FILE), exist_ok=True)

        with open(LOST_FOUND_FILE, 'w', encoding='utf-8') as f:

            json.dump(items, f, indent=2, ensure_ascii=False)

        return True

    except Exception as e:

        print(f"Error saving lost_found.json: {e}")

        return False



_LF_STAFF_ROLES = {'admin', 'staff', 'principal', 'superadmin', 'teacher'}


def _resolve_lf_user():
    """Resolve authenticated identity for Lost & Found routes without trusting query params."""
    user = _academic_user()
    if user:
        return user

    token = (request.headers.get('X-Auth-Token') or request.cookies.get('ngis_token') or '').strip()
    if token:
        for role, email in {
            'admin': 'admin@ngis.edu.kh', 'principal': 'principal@ngis.edu.kh',
            'teacher': 'teacher@ngis.edu.kh', 'student': 'student@ngis.edu.kh',
            'parent': 'parent@ngis.edu.kh', 'staff': 'staff@ngis.edu.kh',
            'superadmin': 'admin@ngis.edu.kh',
        }.items():
            if token == f'mock-jwt-token-{role}':
                u = dict(AUTH_USERS[email])
                u['role'] = role
                if role == 'student':
                    u['id'] = '2026-STD-0142'
                return u
        if token.startswith('um-session-'):
            try:
                from user_management_api import resolve_store_session
                u = resolve_store_session(token[len('um-session-'):])
                if u:
                    return u
            except Exception:
                pass

    actor_email = urllib.parse.unquote(request.cookies.get('ngis_actor') or '').strip().lower()
    if actor_email and actor_email in AUTH_USERS:
        u = dict(AUTH_USERS[actor_email])
        if u.get('role') == 'student':
            u['id'] = '2026-STD-0142'
        return u

    return None


def _require_lf_auth():
    user = _resolve_lf_user()
    if not user:
        return None, (jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required.'}}), 401)
    return user, None


def _require_lf_staff():
    user = _resolve_lf_user()
    if not user:
        return None, (jsonify({'error': {'code': 'UNAUTHORIZED', 'message': 'Authentication required. Only authorized school staff may perform this action.'}}), 401)
    if (user.get('role') or '').lower() not in _LF_STAFF_ROLES:
        return None, (jsonify({'error': {'code': 'FORBIDDEN', 'message': 'Student accounts have read-only access to Lost & Found.'}}), 403)
    return user, None


def _is_lf_published(item):
    if item.get('published') is False:
        return False
    status = (item.get('status') or 'active').strip().lower()
    return status not in ('archived', 'draft', 'rejected')


def sanitize_item_for_user(item, user_role='student', current_user_id=''):
    """Enforce strict read-only data sanitization for non-staff callers."""
    is_staff = (user_role or '').lower() in _LF_STAFF_ROLES
    if is_staff:
        return dict(item)

    item_type = (item.get('type') or 'lost').strip().lower()
    campus = item.get('campus') or 'Sensok'
    location = item.get('location') or 'Campus Grounds'
    raw_custody = (item.get('custodyLocation') or '').strip()

    if item_type == 'found':
        if not raw_custody or raw_custody.lower() in ('with reporter', 'with finder', 'with finder (contact me)'):
            collection_location = f"{campus} Campus Reception Desk"
        else:
            collection_location = raw_custody
        default_instr = (
            f"Please visit {collection_location} ({campus} Campus) during school hours with your Student ID to verify ownership and collect this item."
        )
    else:
        collection_location = ''
        default_instr = (
            f"Last seen near {location} ({campus} Campus). If you find this item, please hand it in to the {campus} Campus Reception Desk or Lost Property Office."
        )

    staff_instructions = (item.get('staffInstructions') or item.get('instructions') or '').strip() or default_instr

    # Strip private evidence, claims, audit logs, and all reporter PII for students.
    return {
        'id': item.get('id'),
        'refId': item.get('refId'),
        'type': item_type,
        'title': item.get('title') or 'Untitled Item',
        'category': (item.get('category') or 'other').lower(),
        'campus': campus,
        'location': location,
        'collectionLocation': collection_location,
        'staffInstructions': staff_instructions,
        'date': item.get('date') or '',
        'time': item.get('time') or '',
        'status': item.get('status') or 'active',
        'description': item.get('description') or '',
        'image': item.get('image') or '',
        'createdAt': item.get('createdAt') or '',
        'updatedAt': item.get('updatedAt') or '',
    }



@app.route('/api/lost-found', methods=['GET'])

def get_lost_found():

    user = _resolve_lf_user()
    user_role = (user.get('role') or 'student').lower() if user else 'student'
    current_user_id = (user.get('id') or '') if user else ''
    is_staff = user_role in _LF_STAFF_ROLES

    type_ = request.args.get('type')

    category = request.args.get('category')

    status = request.args.get('status')

    campus = request.args.get('campus')

    search = request.args.get('search', '').strip().lower()

    reporter_id = request.args.get('reporterId') if is_staff else None

    items = load_lost_found_items()
    if not is_staff:
        items = [i for i in items if _is_lf_published(i)]



    if type_ and type_ != 'all':

        items = [i for i in items if i.get('type') == type_]

    if category and category != 'all':

        items = [i for i in items if i.get('category', '').lower() == category.lower()]

    if status and status != 'all':

        items = [i for i in items if i.get('status', '').lower() == status.lower()]

    if campus and campus != 'all':

        items = [i for i in items if i.get('campus', '').lower() == campus.lower()]

    if reporter_id:

        items = [i for i in items if str(i.get('reporterId')) == str(reporter_id)]

    if search:

        items = [i for i in items if (

            search in i.get('title', '').lower() or

            search in i.get('description', '').lower() or

            search in i.get('location', '').lower() or

            search in i.get('category', '').lower() or

            search in i.get('refId', '').lower()

        )]



    sanitized = [sanitize_item_for_user(i, user_role, current_user_id) for i in items]

    return jsonify({

        'data': sanitized,

        'meta': {

            'total': len(sanitized),

            'filters': {'type': type_, 'category': category, 'status': status, 'campus': campus}

        }

    })



@app.route('/api/lost-found/<int:item_id>', methods=['GET'])

def get_lost_found_item(item_id):

    user = _resolve_lf_user()
    user_role = (user.get('role') or 'student').lower() if user else 'student'
    current_user_id = (user.get('id') or '') if user else ''
    is_staff = user_role in _LF_STAFF_ROLES

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item or (not is_staff and not _is_lf_published(item)):

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404

    clean = sanitize_item_for_user(item, user_role, current_user_id)

    return jsonify({'data': clean})



@app.route('/api/lost-found', methods=['POST'])

def create_lost_found_item():

    user, err = _require_lf_auth()
    if err:
        return err

    user_role = (user.get('role') or 'student').lower()
    is_staff = user_role in _LF_STAFF_ROLES

    data = request.get_json() or {}

    type_ = data.get('type')

    title = data.get('title') or data.get('item')

    category = data.get('category', 'other')

    description = data.get('description', '')

    location = data.get('location', '')

    campus = data.get('campus', 'Sensok')

    date_val = data.get('date', datetime.now().strftime('%Y-%m-%d'))

    time_val = data.get('time', datetime.now().strftime('%I:%M %p'))



    if not type_ or type_ not in ['lost', 'found']:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Type must be "lost" or "found"'}}), 400

    if not title or not description or not location:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Title, description, and location are required'}}), 400



    items = load_lost_found_items()

    new_num = max([i.get('id', 100) for i in items], default=100) + 1

    ref_id = f"LF-{datetime.now().year}-{new_num:04d}"



    now_iso = datetime.now().isoformat()

    auth_id = str(user.get('id') or '2026-STD-0142')
    auth_name = str(user.get('name') or f"{user.get('firstName', '')} {user.get('lastName', '')}".strip() or 'Student User')
    reporter_id = data.get('reporterId', auth_id) if is_staff else auth_id
    reporter_name = data.get('reporterName', auth_name) if is_staff else auth_name
    reporter_role = data.get('reporterRole', user_role) if is_staff else user_role



    entry = {

        'id': new_num,

        'refId': ref_id,

        'type': type_,

        'title': title.strip(),

        'category': category.lower(),

        'campus': campus,

        'location': location.strip(),

        'date': date_val,

        'time': time_val,

        'status': 'active',

        'description': description.strip(),

        'privateDetails': data.get('privateDetails', '').strip(),

        'custodyLocation': data.get('custodyLocation', 'With Reporter' if type_ == 'lost' else 'School Reception'),

        'handedToStaff': bool(data.get('handedToStaff', False)),

        'contactMethod': data.get('contactMethod', 'email'),

        'reporterId': reporter_id,

        'reporterName': reporter_name,

        'reporterRole': reporter_role,

        'reporterGrade': data.get('reporterGrade', 'Student'),

        'image': data.get('image') or data.get('photo') or '',

        'claims': [],

        'auditLog': [

            {

                'action': 'reported',

                'by': reporter_name,

                'role': reporter_role,

                'date': now_iso,

                'notes': f'Initial {type_} report submitted.'

            }

        ],

        'createdAt': now_iso,

        'updatedAt': now_iso

    }



    items.insert(0, entry)

    save_lost_found_items(items)

    return jsonify({'data': sanitize_item_for_user(entry, user_role, reporter_id), 'message': 'Report submitted successfully'}), 201



@app.route('/api/lost-found/<int:item_id>', methods=['PUT'])

def update_lost_found_item(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    updater_name = data.get('updatedBy', 'Staff Member')

    updater_role = data.get('updaterRole', 'staff')

    action_note = data.get('notes', 'Listing updated')



    allowed_fields = ['title', 'category', 'campus', 'location', 'description', 'status', 'custodyLocation', 'handedToStaff', 'privateDetails', 'image']

    for field in allowed_fields:

        if field in data:

            item[field] = data[field]



    now_iso = datetime.now().isoformat()

    item['updatedAt'] = now_iso

    item.setdefault('auditLog', []).append({

        'action': data.get('action', 'updated'),

        'by': updater_name,

        'role': updater_role,

        'date': now_iso,

        'notes': action_note

    })



    save_lost_found_items(items)

    return jsonify({'data': item, 'message': 'Item updated successfully'})

@app.route('/api/lost-found/<int:item_id>', methods=['DELETE'])
def delete_lost_found_item(item_id):
    user, err = _require_lf_staff()
    if err:
        return err
    items = load_lost_found_items()
    item = next((i for i in items if i.get('id') == item_id), None)
    if not item:
        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404
    items = [i for i in items if i.get('id') != item_id]
    save_lost_found_items(items)
    return jsonify({'status': 'success', 'message': 'Item listing removed successfully'})



@app.route('/api/lost-found/<int:item_id>/claim', methods=['POST'])

def claim_lost_found_item(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    proof_desc = data.get('proofDescription', '').strip()

    if not proof_desc:

        return jsonify({'error': {'code': 'VALIDATION_ERROR', 'message': 'Ownership proof or distinguishing details required'}}), 400



    now_iso = datetime.now().isoformat()

    claim_id = f"CLM-{int(datetime.now().timestamp()) % 100000}"

    claim = {

        'id': claim_id,

        'claimantId': data.get('claimantId', '2026-STD-0144'),

        'claimantName': data.get('claimantName', 'Student Claimant'),

        'claimantRole': data.get('claimantRole', 'student'),

        'claimantGrade': data.get('claimantGrade', 'Student'),

        'proofDescription': proof_desc,

        'status': 'under_review',

        'contactMethod': data.get('contactMethod', 'email'),

        'submittedAt': now_iso,

        'staffNotes': ''

    }



    item.setdefault('claims', []).append(claim)

    if item['status'] == 'active':

        item['status'] = 'matching'

    item['updatedAt'] = now_iso

    item.setdefault('auditLog', []).append({

        'action': 'claim_submitted',

        'by': claim['claimantName'],

        'role': claim['claimantRole'],

        'date': now_iso,

        'notes': f'Claim #{claim_id} submitted with private proof.'

    })



    save_lost_found_items(items)

    return jsonify({'data': claim, 'message': 'Ownership claim submitted successfully. Staff will review your evidence.'}), 201



@app.route('/api/lost-found/<int:item_id>/claims/<claim_id>', methods=['PUT'])

def review_claim(item_id, claim_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    claim = next((c for c in item.get('claims', []) if str(c.get('id')) == str(claim_id)), None)

    if not claim:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Claim not found'}}), 404



    new_status = data.get('status')

    staff_notes = data.get('staffNotes', '').strip()

    reviewer_name = data.get('reviewerName', 'Lost & Found Staff')

    reviewer_role = data.get('reviewerRole', 'staff')



    if new_status in ['approved', 'rejected', 'verified', 'ready_for_collection', 'info_requested', 'under_review']:

        claim['status'] = new_status

        claim['staffNotes'] = staff_notes

        now_iso = datetime.now().isoformat()

        claim['reviewedAt'] = now_iso

        claim['reviewedBy'] = reviewer_name



        if new_status in ['approved', 'ready_for_collection']:

            item['status'] = 'ready_for_collection'

        elif new_status == 'rejected' and all(c.get('status') == 'rejected' for c in item.get('claims', [])):

            item['status'] = 'active'
        elif new_status in ['info_requested', 'under_review']:
            if item.get('status') == 'active':
                item['status'] = 'matching'



        item['updatedAt'] = now_iso

        item.setdefault('auditLog', []).append({

            'action': f'claim_{new_status}',

            'by': reviewer_name,

            'role': reviewer_role,

            'date': now_iso,

            'notes': f'Claim #{claim_id} set to {new_status}. {staff_notes}'

        })



        save_lost_found_items(items)

        return jsonify({'data': claim, 'message': f'Claim status updated to {new_status}'})



    return jsonify({'error': {'code': 'INVALID_STATUS', 'message': 'Invalid claim status'}}), 400



@app.route('/api/lost-found/<int:item_id>/return', methods=['POST'])

def return_lost_found_item(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    data = request.get_json() or {}

    items = load_lost_found_items()

    item = next((i for i in items if i.get('id') == item_id), None)

    if not item:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    handed_to = data.get('handedOverTo', 'Verified Owner')

    staff_name = data.get('handedOverBy', 'Authorized Staff')

    staff_role = data.get('staffRole', 'staff')

    handover_loc = data.get('handoverLocation', 'Main Reception Desk')

    notes = data.get('notes', 'Physical item successfully handed over and signed.')



    now_iso = datetime.now().isoformat()

    item['status'] = 'returned'

    item['custodyLocation'] = f'Returned to {handed_to}'

    item['updatedAt'] = now_iso

    item.setdefault('auditLog', []).append({

        'action': 'returned',

        'by': staff_name,

        'role': staff_role,

        'date': now_iso,

        'notes': f'Item returned to {handed_to} at {handover_loc}. {notes}'

    })



    save_lost_found_items(items)

    return jsonify({'data': item, 'message': 'Item successfully marked as returned and case closed.'})



@app.route('/api/lost-found/<int:item_id>/matches', methods=['GET'])

def get_lost_found_matches(item_id):

    user, err = _require_lf_staff()
    if err:
        return err

    items = load_lost_found_items()

    target = next((i for i in items if i.get('id') == item_id), None)

    if not target:

        return jsonify({'error': {'code': 'NOT_FOUND', 'message': 'Item not found'}}), 404



    opposite_type = 'found' if target.get('type') == 'lost' else 'lost'

    candidates = [i for i in items if i.get('type') == opposite_type and i.get('status') != 'archived']



    def tokenize(text):

        return set(w for w in re.findall(r'[a-zA-Z0-9]{3,}', (text or '').lower()) if w not in {'with', 'from', 'room', 'floor', 'hall', 'near', 'the', 'and', 'for'})



    target_tokens = tokenize(target.get('title', '') + ' ' + target.get('description', ''))

    scored_matches = []



    for cand in candidates:

        score = 0

        reasons = []



        if cand.get('category', '').lower() == target.get('category', '').lower():

            score += 40

            reasons.append(f"Matching category: {cand.get('category').capitalize()}")



        if cand.get('campus', '').lower() == target.get('campus', '').lower():

            score += 20

            reasons.append(f"Same campus: {cand.get('campus')}")



        cand_tokens = tokenize(cand.get('title', '') + ' ' + cand.get('description', ''))

        common = target_tokens.intersection(cand_tokens)

        if common:

            kw_points = min(30, len(common) * 10)

            score += kw_points

            reasons.append(f"Keyword matches: {', '.join(list(common)[:4])}")



        try:

            d1 = datetime.strptime(target.get('date'), '%Y-%m-%d')

            d2 = datetime.strptime(cand.get('date'), '%Y-%m-%d')

            diff_days = abs((d1 - d2).days)

            if diff_days <= 3:

                score += 10

                reasons.append(f"Reported within {diff_days} days of each other")

        except:

            pass



        if score >= 40:

            scored_matches.append({

                'item': cand,

                'score': min(100, score),

                'reasons': reasons

            })



    scored_matches.sort(key=lambda x: x['score'], reverse=True)

    return jsonify({'data': scored_matches[:6]})



@app.route('/api/lost-found/upload', methods=['POST'])

def upload_lost_found_photo():

    user, err = _require_lf_auth()
    if err:
        return err

    if 'file' in request.files:

        file = request.files['file']

        if file.filename == '':

            return jsonify({'error': {'code': 'EMPTY_FILE', 'message': 'No file selected'}}), 400

        ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else 'jpg'

        if ext not in ['jpg', 'jpeg', 'png', 'webp']:

            return jsonify({'error': {'code': 'INVALID_TYPE', 'message': 'Only JPG, PNG, and WebP images allowed'}}), 400

        

        filename = f"lf_{int(datetime.now().timestamp())}_{uuid.uuid4().hex[:6]}.{ext}"

        filepath = os.path.join(UPLOAD_DIR, filename)

        file.save(filepath)

        url = f"assets/uploads/lostfound/{filename}"

        return jsonify({'url': url, 'message': 'Photo uploaded successfully'})



    data = request.get_json() or {}

    base64_data = data.get('image')

    if base64_data and 'base64,' in base64_data:

        try:

            header, encoded = base64_data.split('base64,', 1)

            ext = 'png' if 'png' in header else 'jpg'

            decoded = base64.b64decode(encoded)

            filename = f"lf_{int(datetime.now().timestamp())}_{uuid.uuid4().hex[:6]}.{ext}"

            filepath = os.path.join(UPLOAD_DIR, filename)

            with open(filepath, 'wb') as f:

                f.write(decoded)

            url = f"assets/uploads/lostfound/{filename}"

            return jsonify({'url': url, 'message': 'Photo uploaded successfully'})

        except Exception as e:

            return jsonify({'error': {'code': 'UPLOAD_FAILED', 'message': str(e)}}), 500



    return jsonify({'error': {'code': 'NO_IMAGE', 'message': 'No image data provided'}}), 400



@app.route('/api/lost-found/stats', methods=['GET'])

def get_lost_found_stats():

    user = _resolve_lf_user()
    is_staff = bool(user and (user.get('role') or '').lower() in _LF_STAFF_ROLES)
    items = load_lost_found_items()
    if not is_staff:
        items = [i for i in items if _is_lf_published(i)]
        return jsonify({
            'data': {
                'total': len(items),
                'lost': len([i for i in items if i.get('type') == 'lost']),
                'found': len([i for i in items if i.get('type') == 'found']),
                'returned': len([i for i in items if i.get('status') == 'returned']),
            }
        })

    user_id = (user.get('id') if user else None) or request.args.get('userId', '2026-STD-0144')

    pending_claims = sum(len([c for c in i.get('claims', []) if c.get('status') in ['under_review', 'info_requested']]) for i in items)

    stats = {

        'total': len(items),

        'lost': len([i for i in items if i.get('type') == 'lost']),

        'found': len([i for i in items if i.get('type') == 'found']),

        'active': len([i for i in items if i.get('status') == 'active']),

        'matching': len([i for i in items if i.get('status') == 'matching']),

        'ready': len([i for i in items if i.get('status') == 'ready_for_collection']),

        'returned': len([i for i in items if i.get('status') == 'returned']),

        'pendingClaims': pending_claims,

        'myReports': len([i for i in items if str(i.get('reporterId')) == str(user_id)]),

    }

    return jsonify({'data': stats})



