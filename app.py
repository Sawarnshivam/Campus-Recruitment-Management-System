from flask import Flask, render_template, request, session, redirect, flash
import re
from werkzeug.security import generate_password_hash, check_password_hash
from config import db
import os
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'shivam_secret_key'

# 🔥 Upload config
UPLOAD_FOLDER = 'static/resumes'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

db.init_app(app)

# import AFTER db init
from models import User, Drive, Application


# 🏠 HOME
@app.route('/')
def home():
    return render_template('home.html')


# 📝 REGISTER
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password_raw = request.form['password']
        role = request.form['role']

        errors = []

        if len(password_raw) < 8:
            errors.append("Password must be at least 8 characters")
        if not re.search(r"[A-Z]", password_raw):
            errors.append("Add at least one uppercase letter")
        if not re.search(r"[a-z]", password_raw):
            errors.append("Add at least one lowercase letter")
        if not re.search(r"[0-9]", password_raw):
            errors.append("Add at least one number")
        if not re.search(r"[^A-Za-z0-9]", password_raw):
            errors.append("Add at least one special character")

        if errors:
            for err in errors:
                flash(err, "danger")
            return redirect('/register')

        password = generate_password_hash(password_raw)

        if User.query.filter_by(email=email).first():
            flash("Email already exists!", "danger")
            return redirect('/register')

        new_user = User(name=name, email=email, password=password, role=role)

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful!", "success")
        return redirect('/login')

    return render_template('register.html')


# 🔐 LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()

        if user and check_password_hash(user.password, request.form['password']):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['role'] = user.role

            if user.role == 'admin':
                return redirect('/admin')
            elif user.role == 'student':
                return redirect('/student')
            else:
                return redirect('/company')

        flash("Invalid credentials", "danger")

    return render_template('login.html')


# 🛡️ ADMIN DASHBOARD
@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect('/login')

    drives = Drive.query.all()
    return render_template('admin_drives.html', drives=drives)


# 🎓 STUDENT DASHBOARD
@app.route('/student')
def student_dashboard():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect('/login')

    user = User.query.get(session['user_id'])

    applications = Application.query.filter_by(student_id=user.id).all()
    applied_drive_ids = [a.drive_id for a in applications]

    return render_template(
        'student_dashboard.html',
        user=user,
        total=len(applications),
        shortlisted=len([a for a in applications if a.status == 'Shortlisted']),
        selected=len([a for a in applications if a.status == 'Selected']),
        rejected=len([a for a in applications if a.status == 'Rejected']),
        drives=Drive.query.filter_by(status='Approved').all(),
        applied_drive_ids=applied_drive_ids
    )


# 📋 VIEW DRIVES
@app.route('/view_drives')
def view_drives():
    if 'user_id' not in session or session['role'] != 'student':
        return redirect('/login')

    applications = Application.query.filter_by(student_id=session['user_id']).all()
    applied_drive_ids = [a.drive_id for a in applications]

    drives = Drive.query.filter_by(status='Approved').all()

    return render_template('view_drives.html',
                           drives=drives,
                           applied_drive_ids=applied_drive_ids)


# 🏢 COMPANY DASHBOARD
@app.route('/company')
def company_dashboard():
    if 'user_id' not in session or session['role'] != 'company':
        return redirect('/login')

    drives = Drive.query.filter_by(company_id=session['user_id']).all()
    return render_template('company_dashboard.html', drives=drives)


# ➕ CREATE DRIVE
@app.route('/create_drive', methods=['GET', 'POST'])
def create_drive():
    if 'user_id' not in session or session['role'] != 'company':
        return redirect('/login')

    if request.method == 'POST':

        deadline = datetime.strptime(request.form['deadline'], "%Y-%m-%d").date()

        new_drive = Drive(
            company_id=session['user_id'],
            job_title=request.form['job_title'],
            description=request.form['description'],
            eligibility=request.form['eligibility'],
            deadline=deadline   # ✅ FIXED
        )

        db.session.add(new_drive)
        db.session.commit()

        flash("Drive created successfully!", "success")
        return redirect('/company')

    return render_template('create_drive.html')


# 📥 APPLY
@app.route('/apply/<int:drive_id>')
def apply(drive_id):
    if 'user_id' not in session or session['role'] != 'student':
        return redirect('/login')

    existing = Application.query.filter_by(
        student_id=session['user_id'],
        drive_id=drive_id
    ).first()

    if existing:
        flash("Already applied!", "warning")
        return redirect('/student')

    db.session.add(Application(
        student_id=session['user_id'],
        drive_id=drive_id
    ))
    db.session.commit()

    flash("Applied successfully!", "success")
    return redirect('/student')


# 👨‍🎓 VIEW APPLICANTS
@app.route('/view_applicants/<int:drive_id>')
def view_applicants(drive_id):
    if 'user_id' not in session or session['role'] != 'company':
        return redirect('/login')

    applications = Application.query.filter_by(drive_id=drive_id).all()

    data = []
    for app_obj in applications:
        student = User.query.get(app_obj.student_id)
        data.append({'app': app_obj, 'student': student})

    return render_template('view_applicants.html', data=data)


# 🔄 UPDATE STATUS
@app.route('/update_status/<int:app_id>/<status>')
def update_status(app_id, status):
    if 'user_id' not in session or session['role'] != 'company':
        return redirect('/login')

    app_obj = Application.query.get(app_id)

    if app_obj:
        app_obj.status = status
        db.session.commit()

    return redirect(f'/view_applicants/{app_obj.drive_id}')


# ✅ APPROVE DRIVE
@app.route('/approve_drive/<int:drive_id>')
def approve_drive(drive_id):
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect('/login')

    drive = Drive.query.get(drive_id)
    drive.status = 'Approved'
    db.session.commit()

    return redirect('/admin')


# ❌ CLOSE DRIVE
@app.route('/reject_drive/<int:drive_id>')
def reject_drive(drive_id):
    if 'user_id' not in session or session['role'] != 'admin':
        return redirect('/login')

    drive = Drive.query.get(drive_id)
    drive.status = 'Closed'   # 🔥 FIXED
    db.session.commit()

    return redirect('/admin')


# ✏️ EDIT PROFILE
@app.route('/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])

    if request.method == 'POST':
        user.name = request.form['name']
        user.email = request.form['email']
        user.department = request.form['department']
        user.year = request.form['year']
        user.cgpa = request.form['cgpa']

        file = request.files.get('resume')

        if file and file.filename != "":
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            user.resume = filename

        db.session.commit()

        flash("Profile updated successfully!", "success")
        return redirect('/student')

    return render_template('edit_profile.html', user=user)


# 🚪 LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


if __name__ == '__main__':
    app.run(debug=True)