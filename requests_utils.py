"""
Утилиты для работы с заявками
"""

import json
import os
from config import REQUESTS_FILE
from .file_utils import ensure_dirs
from .user_utils import add_user


def load_requests():
    ensure_dirs()
    if not os.path.exists(REQUESTS_FILE):
        return []
    try:
        with open(REQUESTS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_requests(requests):
    ensure_dirs()
    with open(REQUESTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(requests, f, ensure_ascii=False, indent=2)


def add_request(user_id, username, full_name, role, position):
    requests = load_requests()

    for req in requests:
        if req['user_id'] == user_id and req['status'] == 'pending':
            return False

    role_index = {
        'Участник': '0',
        'Модер': '1',
        'Админ': '4'
    }.get(position, '0')

    requests.append({
        'user_id': user_id,
        'username': username,
        'full_name': full_name,
        'role': role,
        'position': position,
        'role_index': role_index,
        'status': 'pending'
    })
    save_requests(requests)
    return True


def get_pending_requests():
    return [r for r in load_requests() if r['status'] == 'pending']


def get_request_by_user_id(user_id):
    requests = load_requests()
    for r in requests:
        if r['user_id'] == user_id:
            return r
    return None


def approve_request(user_id):
    requests = load_requests()
    for r in requests:
        if r['user_id'] == user_id and r['status'] == 'pending':
            r['status'] = 'approved'
            save_requests(requests)
            add_user(
                user_id=r['user_id'],
                username=r['username'],
                full_name=r['full_name'],
                role=r.get('role_index', '0')
            )
            return True
    return False


def reject_request(user_id):
    requests = load_requests()
    for r in requests:
        if r['user_id'] == user_id and r['status'] == 'pending':
            r['status'] = 'rejected'
            save_requests(requests)
            return True
    return False


def get_requests_count():
    return len(load_requests())


def get_pending_count():
    return len(get_pending_requests())