from utils.json_utils import load_json, save_json

def get_all_courses():
    return load_json('data/courses.json')

def add_course(course_data):
    courses = load_json('data/courses.json')
    courses.append(course_data)
    save_json('data/courses.json', courses)

def register_course(user_id, course_id):
    courses = load_json('data/courses.json')
    for course in courses:
        if course['course_id'] == course_id:
            if user_id not in course['students'] and len(course['students']) < course['capacity']:
                course['students'].append(user_id)
                break
    save_json('data/courses.json', courses)

def unregister_course(user_id, course_id):
    courses = load_json('data/courses.json')
    for course in courses:
        if course['course_id'] == course_id:
            if user_id in course['students']:
                course['students'].remove(user_id)
                break
    save_json('data/courses.json', courses)