
import sqlite3
import os
import cv2
import numpy as np
from datetime import datetime

class DatabaseManager:
    def __init__(self, db_path=None):
        if db_path is None:
            self.db_path = os.path.join(os.getcwd(), r"D:\Mini Project\traffic_violation_detection\violations.db")
        else:
            self.db_path = db_path
        self.ensure_database_exists()

    def ensure_database_exists(self):
        """Ensure the database exists and has required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create tables if they don't exist
        cursor.execute('''CREATE TABLE IF NOT EXISTS violations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            violation_type TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT 'Unknown',
            time TEXT NOT NULL,
            date TEXT NOT NULL,
            image BLOB NOT NULL,
            face BLOB,
            student_name TEXT DEFAULT 'Unknown',
            confidence REAL
        )''')

        # Create tutors table if it doesn't exist
        cursor.execute('''CREATE TABLE IF NOT EXISTS tutors (
            tutor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL
        )''')

        # Create students table if it doesn't exist
        cursor.execute('''CREATE TABLE IF NOT EXISTS students (
            roll_no TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            tutor_id INTEGER,
            department TEXT NOT NULL,
            photo BLOB,
            FOREIGN KEY (tutor_id) REFERENCES tutors(tutor_id)
        )''')

        # Create email_logs table if it doesn't exist
        cursor.execute('''CREATE TABLE IF NOT EXISTS email_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            roll_no TEXT NOT NULL,
            tutor_email TEXT NOT NULL,
            send_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL,
            violation_ids TEXT NOT NULL
        )''')

        # Insert sample data if tables are empty
        cursor.execute("SELECT COUNT(*) FROM tutors")
        if cursor.fetchone()[0] == 0:
            # Insert sample tutors
            sample_tutors = [
                ("Dr. John Smith", "john.smith@college.edu", "Computer Science"),
                ("Dr. Mary Johnson", "mary.johnson@college.edu", "Electronics"),
                ("Dr. Robert Brown", "robert.brown@college.edu", "Mechanical"),
                ("Dr. Lisa Wilson", "lisa.wilson@college.edu", "Information Technology")
            ]
            cursor.executemany("INSERT INTO tutors (name, email, department) VALUES (?, ?, ?)", sample_tutors)

        cursor.execute("SELECT COUNT(*) FROM students")
        if cursor.fetchone()[0] == 0:
            # Insert sample students (without photos for now)
            sample_students = [
                ("CS001", "Alice Cooper", 1, "Computer Science", None),
                ("CS002", "Bob Dylan", 1, "Computer Science", None),
                ("EC001", "Charlie Parker", 2, "Electronics", None),
                ("ME001", "David Bowie", 3, "Mechanical", None),
                ("IT001", "Eve Adams", 4, "Information Technology", None)
            ]
            cursor.executemany("INSERT INTO students (roll_no, name, tutor_id, department, photo) VALUES (?, ?, ?, ?, ?)", sample_students)

        conn.commit()
        conn.close()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def authenticate_teacher(self, email, password):
        """Authenticate teacher login"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT name, email FROM tutors WHERE email = ?", (email,))
        result = cursor.fetchone()
        conn.close()

        # Simple password check (in production, use proper hashing)
        if result and password == "12345678":
            return {"name": result[0], "email": result[1]}
        return None

    def get_dashboard_stats(self):
        """Get dashboard statistics"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM violations")
        violations_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM students")
        students_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM email_logs")
        emails_count = cursor.fetchone()[0]

        cursor.execute('''
            SELECT id, violation_type, student_name, date, time
            FROM violations
            ORDER BY id DESC LIMIT 5
        ''')
        recent_violations = cursor.fetchall()

        conn.close()

        return {
            "violations_count": violations_count,
            "students_count": students_count,
            "emails_count": emails_count,
            "recent_violations": recent_violations
        }

    def get_violations(self, filters=None):
        """Get violations with optional filters"""
        conn = self.get_connection()
        cursor = conn.cursor()

        query = "SELECT id, violation_type, student_name, date, time FROM violations WHERE 1=1"
        params = []

        if filters:
            if filters.get("violation_type") and filters["violation_type"] != "All":
                query += " AND violation_type = ?"
                params.append(filters["violation_type"])

            if filters.get("date_filter"):
                query += " AND date LIKE ?"
                params.append(f"%{filters['date_filter']}%")

            if filters.get("student_filter"):
                query += " AND student_name LIKE ?"
                params.append(f"%{filters['student_filter']}%")

        query += " ORDER BY id DESC"
        cursor.execute(query, params)
        violations = cursor.fetchall()
        conn.close()

        return violations

    def get_students(self, filters=None):
        """Get students with optional filters"""
        conn = self.get_connection()
        cursor = conn.cursor()

        query = '''
            SELECT s.roll_no, s.name, s.department, t.name, s.photo
            FROM students s
            LEFT JOIN tutors t ON s.tutor_id = t.tutor_id
            WHERE 1=1
        '''
        params = []

        if filters:
            if filters.get("dept_filter"):
                query += " AND s.department LIKE ?"
                params.append(f"%{filters['dept_filter']}%")

            if filters.get("name_filter"):
                query += " AND s.name LIKE ?"
                params.append(f"%{filters['name_filter']}%")

            if filters.get("roll_filter"):
                query += " AND s.roll_no LIKE ?"
                params.append(f"%{filters['roll_filter']}%")

        query += " ORDER BY s.roll_no"
        cursor.execute(query, params)
        students = cursor.fetchall()
        conn.close()

        return students

    def get_email_logs(self):
        """Get email logs"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, student_name, roll_no, tutor_email, send_time, status
            FROM email_logs
            ORDER BY send_time DESC
        ''')
        logs = cursor.fetchall()
        conn.close()

        return logs

    def get_violation_by_id(self, violation_id):
        """Get specific violation by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, violation_type, student_name, date, time, image
            FROM violations
            WHERE id = ?
        ''', (violation_id,))
        violation = cursor.fetchone()
        conn.close()

        return violation

    def convert_image_to_blob(self, image):
        """Convert OpenCV image to BLOB format for storing in SQLite"""
        _, buffer = cv2.imencode(".jpg", image)
        return buffer.tobytes()

    def blob_to_base64(self, blob_data):
        """Convert blob to base64 for web display"""
        import base64
        return base64.b64encode(blob_data).decode('utf-8')
