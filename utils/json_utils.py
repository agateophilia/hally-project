import json
import os
from flask import flash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR= os.path.join(BASE_DIR , '..','data')
def load_json(path):
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as file:
        return json.load(file)

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as file:
        json.dump(data, file, indent=4, ensure_ascii=False)
def get_user_by_id(user_id):
    users = load_json('data/users.json')
    return next((u for u in users if u['user_id'] == user_id), None)

def get_all_courses():
    return load_json('data/courses.json')

def register_course(user_id, course_id):
    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['user_id'] == user_id), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if not user or not course:
        return

    
    if course_id in user.get('courses', []):
        flash('این درس قبلاً اخذ شده است.', 'error')
        return

    
    if course_id in user.get('pending_courses', []):
        flash('این درس در لیست در انتظار پرداخت است.', 'error')
        return

    
    for c_id in user.get('courses', []):
        c = next((co for co in courses if co['course_id'] == c_id), None)
        if c and c['day'] == course['day'] and c['time'] == course['time']:
            flash('❌ این درس با یک درس دیگر در برنامه اصلی تداخل دارد.', 'error')
            return

    
    for c_id in user.get('pending_courses', []):
        c = next((co for co in courses if co['course_id'] == c_id), None)
        if c and c['day'] == course['day'] and c['time'] == course['time']:
            flash('❌ این درس با یک درس دیگر در انتظار پرداخت تداخل دارد.', 'error')
            return

    
    user.setdefault('pending_courses', []).append(course_id)

    save_json('data/users.json', users)

def unregister_course(user_id, course_id):
    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['user_id'] == user_id), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if not user or not course:
        return

    if course_id in user.get('courses', []):
        user['courses'].remove(course_id)

    if user_id in course.get('students', []):
        course['students'].remove(user_id)

    save_json('data/users.json', users)
    save_json('data/courses.json', courses)