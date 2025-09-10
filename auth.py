import sqlite3
import hashlib
import streamlit as st
from datetime import datetime

class Auth:
    def __init__(self):
        self.conn = sqlite3.connect('users.db', check_same_thread=False)
        self.create_users_table()

    def create_users_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        self.conn.commit()

    def hash_password(self, password):
        """Hash a password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def signup_user(self, username, password, email):
        """Register a new user"""
        try:
            cursor = self.conn.cursor()
            hashed_password = self.hash_password(password)
            
            # Check if username already exists
            cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                return False, "Username already exists"

            # Check if email already exists
            cursor.execute("SELECT email FROM users WHERE email = ?", (email,))
            if cursor.fetchone():
                return False, "Email already exists"

            # Insert new user
            cursor.execute(
                "INSERT INTO users (username, password, email) VALUES (?, ?, ?)",
                (username, hashed_password, email)
            )
            self.conn.commit()
            return True, "User registered successfully"
        except Exception as e:
            return False, f"Error during registration: {str(e)}"

    def login_user(self, username, password):
        """Authenticate a user"""
        try:
            cursor = self.conn.cursor()
            hashed_password = self.hash_password(password)
            
            cursor.execute(
                "SELECT * FROM users WHERE username = ? AND password = ?",
                (username, hashed_password)
            )
            user = cursor.fetchone()
            
            if user:
                st.session_state.authenticated = True
                st.session_state.username = username
                return True, "Login successful"
            else:
                return False, "Invalid username or password"
        except Exception as e:
            return False, f"Error during login: {str(e)}"

    def is_authenticated(self):
        """Check if user is authenticated"""
        return st.session_state.get('authenticated', False)

    def logout_user(self):
        """Logout the current user"""
        st.session_state.authenticated = False
        st.session_state.username = None