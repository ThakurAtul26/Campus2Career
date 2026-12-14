import os
from dotenv import load_dotenv
load_dotenv()
import os
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret-key-before-deployment")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "campus2career")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    enrollment_id = db.Column(db.String(40), unique=True, nullable=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")
    branch = db.Column(db.String(80), default="CSE")
    year = db.Column(db.String(40), default="Final Year")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255), nullable=False)
    option_b = db.Column(db.String(255), nullable=False)
    option_c = db.Column(db.String(255), nullable=False)
    option_d = db.Column(db.String(255), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)
    topic = db.Column(db.String(80), default="General Aptitude")
    difficulty = db.Column(db.String(20), default="Easy")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    correct = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship("User", backref="results")


class CodingTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    topic = db.Column(db.String(80), default="Programming")
    difficulty = db.Column(db.String(20), default="Easy")
    description = db.Column(db.Text, nullable=False)


class TaskCompletion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    task_id = db.Column(db.Integer, db.ForeignKey("coding_task.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("student_id", "task_id"),)


class InterviewSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Activity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship("User")


def log_activity(student_id, message):
    db.session.add(Activity(student_id=student_id, message=message))


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def role_required(role):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if session.get("role") != role:
                flash("You are not allowed to access that page.", "error")
                return redirect(url_for("dashboard"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def current_user():
    return db.session.get(User, session.get("user_id"))


@app.context_processor
def inject_user():
    return {"current_user": current_user(), "now": datetime.utcnow}


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter(
            db.or_(User.email == identity, User.enrollment_id == identity)
        ).first()
        if user and user.active and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            session["role"] = user.role
            flash(f"Welcome, {user.name}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid login details or inactive account.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    u = current_user()
    if u.role == "admin":
        students = User.query.filter_by(role="student").count()
        active_students = User.query.filter_by(role="student", active=True).count()
        tests = Result.query.count()
        avg = db.session.query(db.func.avg(Result.score)).scalar() or 0
        recent = Activity.query.order_by(Activity.created_at.desc()).limit(8).all()
        return render_template("admin_dashboard.html", students=students,
                               active_students=active_students, tests=tests,
                               average=round(avg), recent=recent)
    results = Result.query.filter_by(student_id=u.id).order_by(Result.created_at.desc()).all()
    avg = round(sum(r.score for r in results) / len(results)) if results else 0
    completions = TaskCompletion.query.filter_by(student_id=u.id).count()
    interviews = InterviewSession.query.filter_by(student_id=u.id).count()
    notices = Announcement.query.order_by(Announcement.created_at.desc()).limit(5).all()
    return render_template("student_dashboard.html", results=results, average=avg,
                           completions=completions, interviews=interviews, notices=notices)


@app.route("/admin/students", methods=["GET", "POST"])
@role_required("admin")
def students():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        enrollment = request.form.get("enrollment_id", "").strip()
        email = request.form.get("email", "").strip().lower()
        branch = request.form.get("branch", "CSE").strip()
        if not name or not enrollment or not email:
            flash("Name, enrollment ID and email are required.", "error")
        elif User.query.filter(db.or_(User.email == email, User.enrollment_id == enrollment)).first():
            flash("Email or enrollment ID already exists.", "error")
        else:
            student = User(name=name, enrollment_id=enrollment, email=email,
                           branch=branch, role="student")
            student.set_password("Student@123")
            db.session.add(student)
            db.session.commit()
            flash("Student account created. Temporary password: Student@123", "success")
        return redirect(url_for("students"))
    records = User.query.filter_by(role="student").order_by(User.created_at.desc()).all()
    return render_template("students.html", students=records)


@app.route("/admin/student/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_student(user_id):
    student = User.query.filter_by(id=user_id, role="student").first_or_404()
    student.active = not student.active
    db.session.commit()
    flash("Student account status updated.", "success")
    return redirect(url_for("students"))


@app.route("/admin/student/<int:user_id>/reset", methods=["POST"])
@role_required("admin")
def reset_student(user_id):
    student = User.query.filter_by(id=user_id, role="student").first_or_404()
    student.set_password("Student@123")
    db.session.commit()
    flash("Password reset to temporary password Student@123. Ask the student to change it after login.", "success")
    return redirect(url_for("students"))


@app.route("/admin/questions", methods=["GET", "POST"])
@role_required("admin")
def questions():
    if request.method == "POST":
        q = Question(
            question=request.form.get("question", "").strip(),
            option_a=request.form.get("a", "").strip(),
            option_b=request.form.get("b", "").strip(),
            option_c=request.form.get("c", "").strip(),
            option_d=request.form.get("d", "").strip(),
            correct_option=request.form.get("correct", "A"),
            topic=request.form.get("topic", "General Aptitude").strip(),
            difficulty=request.form.get("difficulty", "Easy")
        )
        if not q.question or not all([q.option_a, q.option_b, q.option_c, q.option_d]):
            flash("Please complete the question and all four options.", "error")
        else:
            db.session.add(q)
            db.session.commit()
            flash("Question published for students.", "success")
        return redirect(url_for("questions"))
    return render_template("questions.html", questions=Question.query.order_by(Question.id.desc()).all())


@app.route("/admin/question/<int:question_id>/delete", methods=["POST"])
@role_required("admin")
def delete_question(question_id):
    q = db.session.get(Question, question_id) or abort(404)
    db.session.delete(q)
    db.session.commit()
    flash("Question deleted.", "success")
    return redirect(url_for("questions"))


@app.route("/admin/announcements", methods=["GET", "POST"])
@role_required("admin")
def announcements():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if title and body:
            db.session.add(Announcement(title=title, body=body))
            db.session.commit()
            flash("Announcement published.", "success")
        else:
            flash("Enter both title and message.", "error")
        return redirect(url_for("announcements"))
    items = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return render_template("announcements.html", announcements=items)


@app.route("/admin/reports")
@role_required("admin")
def reports():
    records = Result.query.order_by(Result.created_at.desc()).all()
    return render_template("reports.html", results=records)


@app.route("/student/aptitude", methods=["GET", "POST"])
@role_required("student")
def aptitude():
    qs = Question.query.order_by(Question.id.asc()).all()
    if request.method == "POST":
        if not qs:
            flash("There are no questions available.", "error")
            return redirect(url_for("aptitude"))
        correct = 0
        for q in qs:
            if request.form.get(str(q.id), "").upper() == q.correct_option:
                correct += 1
        score = round(correct * 100 / len(qs))
        result = Result(student_id=current_user().id, score=score,
                        correct=correct, total=len(qs))
        db.session.add(result)
        log_activity(current_user().id, f"Completed an aptitude test with {score}%")
        db.session.commit()
        flash(f"Test submitted. Your score is {score}% ({correct}/{len(qs)}).", "success")
        return redirect(url_for("progress"))
    return render_template("aptitude.html", questions=qs)


@app.route("/student/coding")
@role_required("student")
def coding():
    tasks = CodingTask.query.order_by(CodingTask.id.asc()).all()
    completed = {x.task_id for x in TaskCompletion.query.filter_by(student_id=current_user().id).all()}
    return render_template("coding.html", tasks=tasks, completed=completed)


@app.route("/student/coding/<int:task_id>/complete", methods=["POST"])
@role_required("student")
def complete_task(task_id):
    task = db.session.get(CodingTask, task_id) or abort(404)
    existing = TaskCompletion.query.filter_by(student_id=current_user().id, task_id=task.id).first()
    if not existing:
        db.session.add(TaskCompletion(student_id=current_user().id, task_id=task.id))
        log_activity(current_user().id, f"Marked coding task complete: {task.title}")
        db.session.commit()
    flash("Task completion saved.", "success")
    return redirect(url_for("coding"))


@app.route("/student/interview", methods=["GET", "POST"])
@role_required("student")
def interview():
    if request.method == "POST":
        db.session.add(InterviewSession(student_id=current_user().id))
        log_activity(current_user().id, "Started a mock interview practice session")
        db.session.commit()
        flash("Practice session recorded. Answer the questions aloud to practise.", "success")
        return redirect(url_for("interview"))
    count = InterviewSession.query.filter_by(student_id=current_user().id).count()
    prompts = [
        "Tell me about yourself.",
        "Explain one academic or personal project you have worked on.",
        "What is the difference between a stack and a queue?",
        "Describe a challenge you solved and what you learned.",
        "Why should we hire you?"
    ]
    return render_template("interview.html", count=count, prompts=prompts)


@app.route("/student/progress")
@role_required("student")
def progress():
    u = current_user()
    results = Result.query.filter_by(student_id=u.id).order_by(Result.created_at.desc()).all()
    completed = TaskCompletion.query.filter_by(student_id=u.id).count()
    interviews = InterviewSession.query.filter_by(student_id=u.id).count()
    return render_template("progress.html", results=results, completed=completed, interviews=interviews)


@app.route("/profile")
@login_required
def profile():
    return render_template("profile.html", user=current_user())


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        u = current_user()
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if not u.check_password(current):
            flash("Current password is incorrect.", "error")
        elif len(new) < 8:
            flash("New password must be at least 8 characters.", "error")
        elif new != confirm:
            flash("New password and confirmation do not match.", "error")
        else:
            u.set_password(new)
            db.session.commit()
            flash("Password changed successfully.", "success")
        return redirect(url_for("settings"))
    return render_template("settings.html")


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


def seed_data():
    if not User.query.filter_by(email="admin@campus2career.com").first():
        admin = User(name="Portal Administrator", email="admin@campus2career.com",
                     role="admin", active=True)
        admin.set_password("Admin@123")
        db.session.add(admin)
    if not User.query.filter_by(enrollment_id="0187CS241051").first():
        student = User(name="Aarav Sharma", enrollment_id="0187CS241051",
                       email="aarav@example.com", role="student", branch="CSE",
                       year="Final Year", active=True)
        student.set_password("Student@123")
        db.session.add(student)
    if Question.query.count() == 0:
        samples = [
            ("Which data structure follows FIFO?", "Stack", "Queue", "Tree", "Graph", "B", "DSA", "Easy"),
            ("What is the time complexity of binary search?", "O(n)", "O(log n)", "O(n²)", "O(1)", "B", "DSA", "Easy"),
            ("Which SQL command retrieves data?", "INSERT", "UPDATE", "SELECT", "DELETE", "C", "DBMS", "Easy"),
            ("Which OOP concept allows the same method name with different forms?", "Encapsulation", "Inheritance", "Polymorphism", "Abstraction", "C", "OOP", "Medium")
        ]
        for x in samples:
            db.session.add(Question(question=x[0], option_a=x[1], option_b=x[2],
                                    option_c=x[3], option_d=x[4], correct_option=x[5],
                                    topic=x[6], difficulty=x[7]))
    if CodingTask.query.count() == 0:
        tasks = [
            ("Reverse a string", "Strings", "Easy", "Write a program that reverses a given string."),
            ("Find the largest element", "Arrays", "Easy", "Given an array, find and print its largest element."),
            ("Check palindrome", "Strings", "Medium", "Check whether a word or number reads the same forward and backward."),
            ("Binary search", "Searching", "Medium", "Implement binary search on a sorted array.")
        ]
        for t in tasks:
            db.session.add(CodingTask(title=t[0], topic=t[1], difficulty=t[2], description=t[3]))
    if Announcement.query.count() == 0:
        db.session.add(Announcement(title="Welcome to Campus2Career",
                                    body="Complete your profile and begin your placement preparation."))
    db.session.commit()


with app.app_context():
    db.create_all()
    seed_data()


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
