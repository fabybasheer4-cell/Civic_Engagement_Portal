
from flask import Flask, render_template, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = 'civic_portal_secret_key_123'

# Connect to database
def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# Create users table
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

    conn.commit()
    conn.close()


# Login page
@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()

        user = conn.execute(
            'SELECT * FROM users WHERE username = ?',
            (username,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']

            return redirect(url_for('dashboard'))

        else:
            return "Invalid username or password!"

    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('home'))

    return render_template(
        'dashboard.html',
        username=session['username'],
        role=session['role']
    )

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))

# Registration page
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        phone_number = request.form['phone_number']

        if password != confirm_password:
            return "Passwords do not match!"

        hashed_password = generate_password_hash(password)

        conn = get_db_connection()

        try:
            conn.execute(
                'INSERT INTO users (username, password, phone_number) VALUES (?, ?, ?)',
                (username, hashed_password, phone_number)
            )
            conn.commit()

            return "Registration successful!"

        except sqlite3.IntegrityError:
            return "Username already exists!"

        finally:
            conn.close()

    return render_template('register.html')


if __name__ == '__main__':
    create_table()
    app.run(debug=True)
