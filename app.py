
from flask import Flask, render_template, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import date

app = Flask(__name__)
app.secret_key = 'civic_portal_secret_key_123'

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


# Database connection
def get_db_connection():
    database_path = os.path.join(BASE_DIR, 'database.db')
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    return conn


# Create database tables
def create_table():
    conn = get_db_connection()

    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user'
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            date TEXT NOT NULL
        )
    ''')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS issues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            date TEXT NOT NULL
        )
    ''')

    # Add status column if it does not already exist
    columns = conn.execute("PRAGMA table_info(issues)").fetchall()

    if 'status' not in [column['name'] for column in columns]:
        conn.execute(
            "ALTER TABLE issues ADD COLUMN status TEXT DEFAULT 'Pending'"
        )

    conn.commit()
    conn.close()


# Login
@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        conn = get_db_connection()
        user = conn.execute(
            'SELECT * FROM users WHERE username = ?', (username,)
        ).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))

            return redirect(url_for('dashboard'))

        return "Invalid username or password!"

    return render_template('login.html')


# Resident dashboard
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('home'))

    if session['role'] != 'user':
        return redirect(url_for('admin_dashboard'))

    conn = get_db_connection()

    announcements = conn.execute(
        'SELECT * FROM announcements ORDER BY id DESC'
    ).fetchall()

    my_issues = conn.execute(
        'SELECT * FROM issues WHERE username = ? ORDER BY id DESC',
        (session['username'],)
    ).fetchall()

    conn.close()

    return render_template(
        'dashboard.html',
        username=session['username'],
        announcements=announcements,
        my_issues=my_issues
    )


# Admin dashboard
@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('home'))

    if session['role'] != 'admin':
        return redirect(url_for('dashboard'))

    conn = get_db_connection()

    announcements = conn.execute(
        'SELECT * FROM announcements ORDER BY id DESC'
    ).fetchall()

    issues = conn.execute(
        'SELECT * FROM issues ORDER BY id DESC'
    ).fetchall()

    conn.close()

    return render_template(
        'admin_dashboard.html',
        username=session['username'],
        announcements=announcements,
        issues=issues
    )


# Add announcement
@app.route('/add_announcement', methods=['POST'])
def add_announcement():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('home'))

    title = request.form['title'].strip()
    content = request.form['content'].strip()

    if not title or not content:
        return "Please enter both a title and announcement."

    conn = get_db_connection()

    conn.execute(
        'INSERT INTO announcements (title, content, date) VALUES (?, ?, ?)',
        (title, content, date.today().strftime('%d-%m-%Y'))
    )

    conn.commit()
    conn.close()

    return redirect(url_for('admin_dashboard'))


# Delete announcement
@app.route('/delete_announcement/<int:announcement_id>', methods=['POST'])
def delete_announcement(announcement_id):

    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('home'))

    conn = get_db_connection()

    conn.execute(
        'DELETE FROM announcements WHERE id = ?',
        (announcement_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('admin_dashboard') + '#announcements')


# Report a local issue
@app.route('/report_issue', methods=['POST'])
def report_issue():
    if 'user_id' not in session or session.get('role') != 'user':
        return redirect(url_for('home'))

    title = request.form['title'].strip()
    description = request.form['description'].strip()

    if not title or not description:
        return "Please fill in all fields."

    conn = get_db_connection()

    conn.execute(
        '''INSERT INTO issues (username, title, description, date, status)
           VALUES (?, ?, ?, ?, ?)''',
        (
            session['username'],
            title,
            description,
            date.today().strftime('%d-%m-%Y'),
            'Pending'
        )
    )

    conn.commit()
    conn.close()

    return redirect(url_for('dashboard') + '#report')


# Update issue status
@app.route('/update_issue_status/<int:issue_id>', methods=['POST'])
def update_issue_status(issue_id):

    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('home'))

    status = request.form['status']

    if status not in ['Pending', 'Resolved']:
        return "Invalid issue status."

    conn = get_db_connection()

    conn.execute(
        'UPDATE issues SET status = ? WHERE id = ?',
        (status, issue_id)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('admin_dashboard'))


# Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))



# Registration
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':

        username = request.form['username'].strip()
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        phone_number = request.form['phone_number'].strip()

        if not username or not password or not confirm_password or not phone_number:
            return render_template(
                'register.html',
                error="Please fill in all fields!"
            )

        if password != confirm_password:
            return render_template(
                'register.html',
                error="Passwords do not match!"
            )

        if len(phone_number) != 10 or not phone_number.isdigit():
            return render_template(
                'register.html',
                error="Phone number must contain exactly 10 digits!"
            )

        hashed_password = generate_password_hash(password)
        conn = get_db_connection()

        try:
            conn.execute(
                '''INSERT INTO users (username, password, phone_number)
                   VALUES (?, ?, ?)''',
                (username, hashed_password, phone_number)
            )

            conn.commit()

            return redirect(url_for('home'))

        except sqlite3.IntegrityError:
            return render_template(
                'register.html',
                error="Username already exists!"
            )

        finally:
            conn.close()

    return render_template('register.html')



if __name__ == '__main__':
    create_table()
    app.run(debug=True)
