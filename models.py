from config import db
from datetime import datetime


# 👤 USER MODEL
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

    role = db.Column(db.String(20), nullable=False)  # admin / student / company

    # 🎓 Student fields
    department = db.Column(db.String(100))
    year = db.Column(db.String(20))
    cgpa = db.Column(db.Float)
    resume = db.Column(db.String(200))

    # 🏢 Company fields
    hr_contact = db.Column(db.String(100))
    website = db.Column(db.String(200))
    is_approved = db.Column(db.Boolean, default=False)

    # 🔥 RELATIONSHIPS
    drives = db.relationship('Drive', backref='company', lazy=True)
    applications = db.relationship('Application', backref='student', lazy=True)

    def __repr__(self):
        return f"<User {self.name}>"


# 💼 DRIVE MODEL
class Drive(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # 🔥 FOREIGN KEY
    company_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    job_title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    eligibility = db.Column(db.String(100))

    deadline = db.Column(db.Date)

    status = db.Column(db.String(20), default='Pending')
    # Pending / Approved / Closed

    # 🔥 RELATIONSHIP
    applications = db.relationship('Application', backref='drive', lazy=True)

    def __repr__(self):
        return f"<Drive {self.job_title}>"


# 📄 APPLICATION MODEL
class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    # 🔥 FOREIGN KEYS
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    drive_id = db.Column(db.Integer, db.ForeignKey('drive.id'), nullable=False)

    application_date = db.Column(db.DateTime, default=datetime.utcnow)

    status = db.Column(db.String(20), default='Applied')
    # Applied / Shortlisted / Selected / Rejected

    def __repr__(self):
        return f"<Application {self.id}>"