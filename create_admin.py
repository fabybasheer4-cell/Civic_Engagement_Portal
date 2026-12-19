
import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash
from app import get_db_connection

username = input("Enter admin username: ")
password = getpass("Enter admin password: ")

conn = get_db_connection()

try:
    conn.execute(
        "INSERT INTO users (username, password, phone_number, role) VALUES (?, ?, ?, ?)",
        (username, generate_password_hash(password), "Admin", "admin")
    )

    conn.commit()
    print("Admin account created successfully!")

except sqlite3.IntegrityError:
    print("This username already exists!")

finally:
    conn.close()
