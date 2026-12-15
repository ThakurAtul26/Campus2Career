<img width="898" height="981" alt="login png" src="https://github.com/user-attachments/assets/9e429cee-3c22-4ff0-be64-a5c84dc86788" />
<img width="1905" height="1032" alt="admin png" src="https://github.com/user-attachments/assets/1f74f747-2305-437c-9845-add55eb29e89" />
<img width="1897" height="1028" alt="student png" src="https://github.com/user-attachments/assets/7627e0e1-a7f9-44f1-9f5c-723253ecbc1f" />
# Campus2Career — Full-stack Admin + Student Portal
Live demo: https://atulthakur26.pythonanywhere.com
A full-stack placement preparation portal built with Flask, SQLAlchemy (SQLite/MySQL), HTML, CSS and JavaScript.

## Features

### Admin
- Admin login and dashboard overview
- Create student accounts
- Activate/deactivate student accounts
- Reset a student's password
- Add and delete aptitude MCQs
- Publish announcements
- View submitted student test results and recent activity
- Change admin password

### Student
- Student login using enrollment ID or email
- Student dashboard
- Attempt published aptitude tests; results are saved in MySQL
- Coding practice task list and completion tracking
- Guided mock interview practice session tracking
- View progress and test history
- View profile
- Change password

## Requirements
- Python 3.10+
- MySQL Server 8.x (or compatible)
- A web browser

## Setup (Windows)

1. Extract the ZIP folder.
2. Open MySQL Workbench or MySQL Command Line and run:

```sql
CREATE DATABASE campus2career;
```

3. Open Command Prompt in the project folder.
4. Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

5. Install packages:

```bash
pip install -r requirements.txt
```

6. Copy `.env.example` to `.env`, then edit the MySQL password and secret key.
   - `DB_USER`: usually `root`
   - `DB_PASSWORD`: your MySQL root password
   - `DB_NAME`: `campus2career`

7. Run the app:

```bash
python app.py
```

8. Open this address in your browser:

```text
http://127.0.0.1:5000
```

The application creates its tables and demo records automatically on first run.

## Demo login

- Admin email: `admin@campus2career.com`
- Admin password: `Admin@123`
- Student enrollment ID: `0187CS241051`
- Student password: `Student@123`

When Admin creates a student, the temporary password is `Student@123`.
Admin's reset-password action also resets a student's password to `Student@123`.
Students should change the temporary password from Account Settings.

## Important project limitations

This is a working academic full-stack model, not a production deployment:
- The coding module records task completion; it does not execute submitted source code.
- The mock interview module gives practice prompts and records sessions; it does not record audio or use an AI evaluation model.
- Forgot-password via email OTP is not included. An administrator can reset student passwords.
- Before deployment, configure a strong `SECRET_KEY`, use HTTPS, add CSRF protection and rate limiting, and use a production WSGI server. Never expose the Flask development server publicly.
- The first-run demo credentials are for local testing only. Change them before any real use.

## Project structure

```text
Campus2Career_FullStack/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── admin_dashboard.html
│   ├── student_dashboard.html
│   ├── students.html
│   ├── questions.html
│   ├── announcements.html
│   ├── reports.html
│   ├── aptitude.html
│   ├── coding.html
│   ├── interview.html
│   ├── progress.html
│   ├── profile.html
│   ├── settings.html
│   └── 404.html
└── static/
    └── style.css
```
