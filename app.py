from flask import Flask, render_template, request, redirect, url_for, session
import os
from utils.user_utils import authenticate_user, register_user, get_user_by_id
from utils.course_utils import get_all_courses, register_course, unregister_course, add_course
from utils.json_utils import load_json , save_json ,get_user_by_id,get_all_courses,register_course,unregister_course
from flask import flash
from uuid import uuid4
from werkzeug.utils import secure_filename
import json


app = Flask(__name__)
app.secret_key = 'your_secret_key'

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        users = load_json('data/users.json')
        email = request.form['email']
        if any(u['email'] == email for u in users):
            flash('این ایمیل قبلاً ثبت شده است.', 'error')
            return redirect(url_for('register'))

        new_user = {
            "user_id": str(uuid4()),
            "name": request.form['name'],
            "email": email,
            "password": request.form['password'],
            "role": "student",
            "courses": []
        }
        users.append(new_user)
        save_json('data/users.json', users)
        session['user_id'] = new_user['user_id']
        session['role'] = 'student'
        return redirect(url_for('student_dashboard'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role')
        email = request.form.get('email')
        password = request.form.get('password')

        users = load_json('data/users.json')

        user = next(
            (u for u in users if u['email'] == email and u['password'] == password and u['role'] == role),
            None
        )

        if user:
            session['user_id'] = user['user_id']
            session['role'] = user['role']
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('ایمیل یا رمز ورود یا نقش انتخاب شده نادرست است.', 'error')

    return render_template('login.html')


#________________________student-dashboard____________________________


@app.route('/student_dashboard')
def student_dashboard():
   
    user = get_user_by_id(session['user_id'])
    if not user or user['role'] != 'student':
        return redirect(url_for('login'))
    
    courses = get_all_courses()
    tests = load_json('data/tests.json')
    answers = load_json('data/answers.json')
    grades = load_json('data/grades.json')

    
    student_courses = [c for c in courses if c['course_id'] in user.get('courses', [])]


    pending_courses = [c for c in courses if c['course_id'] in user.get('pending_courses', [])]
    
    return render_template(
        'student_dashboard.html',
        user=user,
        courses=courses,
        tests=tests,
        answers=answers,
        grades=grades,
        student_courses=student_courses,
        pending_courses=pending_courses
    )


@app.route('/register_course/<course_id>', methods=['POST'])
def register_course_route(course_id):
    
    user_id = session['user_id']
    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['user_id'] == user_id), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if not user or not course:
        flash('درس یا کاربر یافت نشد.', 'error')
        return redirect(url_for('student_dashboard'))

    
    if course_id in user.get('courses', []):
        flash('این درس قبلاً اخذ شده است.', 'error')
        return redirect(url_for('student_dashboard'))

    
    if course_id in user.get('pending_courses', []):
        flash('این درس در انتظار پرداخت است.', 'error')
        return redirect(url_for('student_dashboard'))

    
    for c_id in user.get('courses', []):
        c = next((co for co in courses if co['course_id'] == c_id), None)
        if c and c['day'] == course['day'] and c['time'] == course['time']:
            flash('❌ این درس با یک درس دیگر در برنامه اصلی تداخل دارد.', 'error')
            return redirect(url_for('student_dashboard'))

    
    for c_id in user.get('pending_courses', []):
        c = next((co for co in courses if co['course_id'] == c_id), None)
        if c and c['day'] == course['day'] and c['time'] == course['time']:
            flash('❌ این درس با یک درس دیگر در انتظار پرداخت تداخل دارد.', 'error')
            return redirect(url_for('student_dashboard'))

    
    user.setdefault('pending_courses', []).append(course_id)

   
    for i, u in enumerate(users):
        if u['user_id'] == user_id:
            users[i] = user
            break
    save_json('data/users.json', users)

    flash('درس به لیست در انتظار پرداخت اضافه شد.', 'success')
    return redirect(url_for('student_dashboard'))


@app.route('/take_test/<test_id>', methods=['GET', 'POST'])
def take_test(test_id):
    

    tests = load_json('data/tests.json')
    test = next((t for t in tests if t['test_id'] == test_id), None)
    if not test:
        flash('آزمون یافت نشد.', 'error')
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        answers = {}
        for i in range(len(test['questions'])):
            answers[str(i)] = request.form.get(f'question_{i}', '')

        all_answers = load_json('data/answers.json')
        all_answers.append({
            "user_id": session['user_id'],
            "test_id": test_id,
            "answers": answers
        })
        save_json('data/answers.json', all_answers)

        flash('پاسخ‌های شما با موفقیت ثبت شد. منتظر اعلام نمره باشید.', 'success')
        return redirect(url_for('student_dashboard'))

    return render_template('take_test.html', test=test)

@app.route('/unregister_course/<course_id>')
def unregister_course_route(course_id):
   
    user_id = session['user_id']
    unregister_course(user_id, course_id)
    return redirect(url_for('student_dashboard'))

@app.route('/checkout/<course_id>', methods=['GET', 'POST'])
def checkout(course_id):
   

    user_id = session['user_id']
    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['user_id'] == user_id), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if not user or not course:
        flash('کاربر یا درس پیدا نشد.', 'error')
        return redirect(url_for('student_dashboard'))

    if request.method == 'POST':
        result = request.form.get('result') 

        if result == 'success':
           
            if course_id in user.get('pending_courses', []):
                user['pending_courses'].remove(course_id)

            if course_id not in user.get('courses', []):
                user.setdefault('courses', []).append(course_id)

         
            for i, u in enumerate(users):
                if u['user_id'] == user_id:
                    users[i] = user
                    break

            save_json('data/users.json', users)
            flash('✅ پرداخت موفق انجام شد و درس به برنامه هفتگی شما اضافه شد.', 'success')
        else:
            flash('❌ پرداخت ناموفق بود.', 'error')

        return redirect(url_for('student_dashboard'))

   
    return render_template('checkout.html', course=course)
def get_current_user():
    return get_user_by_id(session.get('user_id'))

@app.route('/remove_pending_course', methods=['POST'])
def remove_pending_course():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = get_current_user()
    users = load_json('data/users.json')
    course_id = request.form.get('course_id')

    if course_id in user.get('pending_courses', []):
        user['pending_courses'].remove(course_id)

    
    for i, u in enumerate(users):
        if u['user_id'] == user['user_id']:
            users[i] = user
            break
    save_json('data/users.json', users)

    flash('درس از لیست در انتظار پرداخت حذف شد.', 'success')
    return redirect(url_for('student_dashboard'))

@app.route('/add_course', methods=['POST'])
def add_course():
   
    course_id = request.form.get('course_id')
    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['user_id'] == session['user_id']), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if user and course:
        

        selected_course = course
        student_courses = [c for c in courses if 'courses' in user and c['course_id'] in user['courses']]

        for existing_course in student_courses:
            if existing_course.get('day') == selected_course.get('day') and existing_course.get('time') == selected_course.get('time'):
                flash('❌ تداخل زمانی با درس دیگر وجود دارد.', 'error')
                return redirect(url_for('student_dashboard'))
            
        if course_id not in user.get('courses', []):
            user.setdefault('courses', []).append(course_id)
            user.setdefault('pending_courses', []).append(course_id)
        
        if session['user_id'] not in course.get('students', []):
            course.setdefault('students', []).append(session['user_id'])

        save_json('data/users.json', users)
        save_json('data/courses.json', courses)
        return redirect(url_for('admin_dashboard'))


#____________________________________________admin-dashboard__________________________________________


@app.route('/admin_dashboard')
def admin_dashboard():
    
    user = get_user_by_id(session['user_id'])
    if user['role'] != 'admin':
        return "دسترسی غیرمجاز"
    
    courses = get_all_courses()
    tests = load_json('data/tests.json')
    answers = load_json('data/answers.json')
    grades = load_json('data/grades.json')
    users = load_json('data/users.json')
    students = [u for u in users if u['role'] == 'student']

    return render_template('admin_dashboard.html', user=user, courses=courses, tests=tests, answers=answers,grades=grades, students=students)


#____________________________________________admin-classes__________________________________________


@app.route('/admin_classes')
def admin_classes():
    courses = load_json('data/courses.json')
    tests = load_json('data/tests.json')
    answers = load_json('data/answers.json')

    for course in courses:
        course['test'] = next((t for t in tests if t.get('course_id') == course['course_id']), None)

    return render_template(
        'admin_classes.html',
        courses=courses,
        tests=tests,
        answers=answers
    )



@app.route('/admin_remove_course', methods=['GET', 'POST'])
def admin_remove_course():
   
    courses = load_json('data/courses.json')
    if request.method == 'POST':
        course_id = request.form.get('course_id')
        courses = [c for c in courses if c['course_id'] != course_id]

        users = load_json('data/users.json')
        for u in users:
            if u['role'] == 'student' and 'courses' in u and course_id in u['courses']:
                u['courses'].remove(course_id)
        save_json('data/courses.json', courses)
        save_json('data/users.json', users)
        return redirect(url_for('admin_classes'))

    return render_template('admin_classes', courses=courses)



@app.route('/add_test', methods=['GET', 'POST'])
def add_test():
    
    courses = load_json('data/courses.json')

    if request.method == 'POST':
        test_id = request.form['test_id']
        course_id = request.form['course_id']
        title = request.form['title']
        questions = request.form.getlist('questions') 

        
        test = {
            "test_id": test_id,
            "course_id": course_id,
            "title": title,
            "questions": [{"text": q} for q in questions]
        }

        tests = load_json('data/tests.json')
        tests.append(test)
        save_json('data/tests.json', tests)

        flash('آزمون با موفقیت اضافه شد.', 'admin')
        return redirect(url_for('admin_classes'))

    return render_template('add_test.html', courses=courses)


@app.route('/create_course', methods=['POST'])
def create_course():
    course_id = request.form['course_id']
    title = request.form['title']
    capacity = int(request.form['capacity'])
    teacher = request.form['teacher']
    day = request.form['day']
    time = request.form['time']
    quiz_raw = request.form.get('quiz', '')
    quiz = [q.strip() for q in quiz_raw.split(',')] if quiz_raw else []
    file = request.files.get('content_file')
    filename = ''
    if file and file.filename:  
        filename = secure_filename(file.filename)
        os.makedirs('static/uploads', exist_ok=True)
        file.save(os.path.join('static/uploads', filename))
    content = filename 
    courses = get_all_courses()
    if any(c['course_id'] == course_id for c in courses):
        flash('❌ شناسه دوره تکراری است.', 'error,admin')
        return redirect(url_for('admin_classes'))
    new_course = {
        'course_id': course_id,
        'title': title,
        'capacity': capacity,
        'teacher': teacher,
        'day': day,
        'time': time,
        'content': content,
        'quiz': quiz,
        'students': [] }
    courses.append(new_course)
    save_json('data/courses.json', courses)  

    flash('✅ دوره با موفقیت ایجاد شد', 'admin')
    return redirect(url_for('admin_classes'))    

@app.route('/upload_content/<course_id>', methods=['POST'])
def upload_course_content(course_id):
    courses = get_all_courses()
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if not course:
        flash('دوره پیدا نشد.', 'error,admin')
        return redirect(url_for('admin_classes'))

    file = request.files.get('content_file')
    if file:
        filename = secure_filename(file.filename)
        os.makedirs('static/uploads', exist_ok=True)
        filepath = os.path.join('static/uploads', filename)
        file.save(filepath)
        course['content'] = filename
        save_json('data/courses.json', courses)
        flash('✅ فایل با موفقیت اضافه شد.', 'admin')
    else:
        flash('❌ فایل انتخاب نشده است.', 'error,admin')

    return redirect(url_for('admin_classes'))



@app.route('/grade_test/<test_id>', methods=['GET', 'POST'])
def grade_test(test_id):
    answers = load_json('data/answers.json')
    grades = load_json('data/grades.json')
    users = load_json('data/users.json')

    test_answers = [a for a in answers if a['test_id'] == test_id]

    for a in test_answers:
        user = next((u for u in users if u['id'] == a['user_id']), None)
        a['user_name'] = user['name'] if user else a['user_id']

    if request.method == 'POST':
        user_id = request.form.get('user_id')
        test_id_form = request.form.get('test_id')
        course_id = request.form.get('course_id')
        score_str = request.form.get('score')

        if score_str and user_id and test_id_form:
            try:
                score = float(score_str)
            except ValueError:
                score = None

            if score is not None:
                existing = next((g for g in grades if g['user_id'] == user_id and g['test_id'] == test_id_form), None)
                if existing:
                    existing['score'] = score
                else:
                    grades.append({
                        "user_id": user_id,
                        "test_id": test_id_form,
                        "course_id": course_id,
                        "score": score
                    })
                save_json('data/grades.json', grades)
                flash('نمره با موفقیت ثبت شد.', 'admin')
            else:
                flash('مقدار نمره نامعتبر است.', 'error,admin')
        else:
            flash('اطلاعات فرم ناقص است.', 'error,admin')

        return redirect(url_for('admin_classes'))

    return render_template(
        'grade_test.html',
        test_id=test_id,
        answers=test_answers,
        grades=grades,
        users=users
    )

#_______________________________admin-students_________________________________


@app.route("/admin_dashboard/students")
def admin_students():
    
    with open("data/users.json", "r", encoding="utf-8") as f:
        users = json.load(f)

    with open("data/courses.json", "r", encoding="utf-8") as f:
        courses = json.load(f)

    students = [u for u in users if u.get("role") == "student"]

    return render_template(
        "admin_students.html",
        students=students,
        courses=courses
    )

@app.route('/remove_student', methods=['POST'])
def remove_student():
    
    student_email = request.form.get('student_email')
    course_id = request.form.get('course_id')

    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['email'] == student_email), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)
    if not user or user['role'] != 'student' or not course:
        flash('❌ کاربر یا درس پیدا نشد.', 'error,admin')
        return redirect(url_for('admin_students'))

    if course_id in user.get('courses', []):
        user['courses'].remove(course_id)
    if user['user_id'] in course.get('students', []):
        course['students'].remove(user['user_id'])

    save_json('data/users.json', users)
    save_json('data/courses.json', courses)

    flash('✅ دانشجو از درس حذف شد.', 'admin')
    return redirect(url_for('admin_students'))



@app.route('/enroll_student', methods=['POST'])
def enroll_student():
    
    student_email = request.form.get('student_email')
    course_id = request.form.get('course_id')

    users = load_json('data/users.json')
    courses = load_json('data/courses.json')

    user = next((u for u in users if u['email'] == student_email), None)
    course = next((c for c in courses if c['course_id'] == course_id), None)

    if not user or user['role'] != 'student' or not course:
        flash('❌ کاربر یا درس پیدا نشد.', 'error,admin')
        return redirect(url_for('admin_students'))

    if course_id in user.get('courses', []):
        flash('⚠️ دانشجو قبلاً در این درس ثبت‌نام شده.', 'error,admin')
        return redirect(url_for('admin_students'))

    user.setdefault('courses', []).append(course_id)
    course.setdefault('students', []).append(user['user_id'])
    save_json('data/users.json', users)
    save_json('data/courses.json', courses)

    flash('✅ دانشجو با موفقیت ثبت‌نام شد.', 'admin')
    return redirect(url_for('admin_students'))


@app.route('/admin_add_student', methods=['POST'])
def admin_add_student():

    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    users = load_json('data/users.json')
    
    
    if any(u['email'] == email for u in users):
        flash('این ایمیل قبلاً ثبت شده است.', 'error,admin')
        return redirect(url_for('admin_students'))

    new_student = {
        "user_id": str(uuid4()),
        "name": name,
        "email": email,
        "password": password,
        "role": "student",
        "courses": []
    }

    users.append(new_student)
    save_json('data/users.json', users)
    flash('دانشجوی جدید با موفقیت اضافه شد.', 'admin')
    return redirect(url_for('admin_students'))

#__________________________________admin-admins________________________________

@app.route('/admin_admins')
def admin_admins():

    users = load_json('data/users.json')
    admins = [u for u in users if u.get('role') == 'admin']

    return render_template('admin_admins.html', admins=admins)

@app.route('/add_admin', methods=['POST'])
def add_admin():
 

    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')

    users = load_json('data/users.json')

    
    if any(u['email'] == email for u in users):
        flash('ایمیل تکراری است.', 'error,admin')
        return redirect(url_for('admin_admins'))

    new_admin = {
        "user_id": str(uuid4()),
        "name": name,
        "email": email,
        "password": password,
        "role": "admin"
    }

    users.append(new_admin)
    save_json('data/users.json', users)
    flash('مدیر جدید با موفقیت اضافه شد.', 'admin')
    return redirect(url_for('admin_admins'))

@app.route('/remove_admin', methods=['POST'])
def remove_admin():
   
    user_id = request.form.get('user_id')
    users = load_json('data/users.json')
    users = [u for u in users if u['user_id'] != user_id]
    save_json('data/users.json', users)
    flash('ادمین با موفقیت حذف شد.', 'admin')
    return redirect(url_for('admin_admins'))




if __name__ == '__main__':
    app.run(debug=True)