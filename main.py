
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import os
import json
import threading
from werkzeug.utils import secure_filename
from backend.database import DatabaseManager
from backend.detection import ViolationDetector
from backend.emailer import EmailSender

# Create Flask app
app = Flask(__name__)
app.secret_key = 'traffic_violation_detection_secret_key_2024'

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize database
db_manager = DatabaseManager()

# Global variables for processing
processing_status = {"status": "idle", "progress": 0, "message": "Ready"}
processing_thread = None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def update_processing_status(status, progress=0, message=""):
    global processing_status
    processing_status = {"status": status, "progress": progress, "message": message}

def process_video_async(video_path):
    """Process video in background thread"""
    global processing_status

    def progress_callback(progress):
        update_processing_status("processing", progress, f"Processing video... {progress}%")

    def status_callback(message):
        update_processing_status("processing", processing_status.get("progress", 0), message)

    try:
        detector = ViolationDetector(db_manager)
        success = detector.process_video(video_path, progress_callback, status_callback)

        if success:
            update_processing_status("completed", 100, "Video processing completed successfully!")
        else:
            update_processing_status("error", 0, "Error processing video")
    except Exception as e:
        update_processing_status("error", 0, f"Error: {str(e)}")

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = db_manager.authenticate_teacher(email, password)
        if user:
            session['user'] = user
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid credentials', 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    stats = db_manager.get_dashboard_stats()
    return render_template('dashboard.html', 
                         user=session['user'], 
                         stats=stats)

@app.route('/violations')
def violations():
    if 'user' not in session:
        return redirect(url_for('login'))

    # Get filter parameters
    filters = {
        "violation_type": request.args.get('violation_type', 'All'),
        "date_filter": request.args.get('date_filter', ''),
        "student_filter": request.args.get('student_filter', '')
    }

    violations_data = db_manager.get_violations(filters)
    return render_template('violations.html', 
                         user=session['user'],
                         violations=violations_data,
                         filters=filters)

@app.route('/students')
def students():
    if 'user' not in session:
        return redirect(url_for('login'))

    # Get filter parameters
    filters = {
        "dept_filter": request.args.get('dept_filter', ''),
        "name_filter": request.args.get('name_filter', ''),
        "roll_filter": request.args.get('roll_filter', '')
    }

    students_data = db_manager.get_students(filters)
    return render_template('students.html', 
                         user=session['user'],
                         students=students_data,
                         filters=filters)

@app.route('/detection')
def detection():
    if 'user' not in session:
        return redirect(url_for('login'))

    return render_template('detection.html', user=session['user'])

@app.route('/email_logs')
def email_logs():
    if 'user' not in session:
        return redirect(url_for('login'))

    logs = db_manager.get_email_logs()
    return render_template('email_logs.html', 
                         user=session['user'],
                         logs=logs)

@app.route('/upload_video', methods=['POST'])
def upload_video():
    if 'user' not in session:
        return jsonify({"success": False, "message": "Not authenticated"})

    if 'video' not in request.files:
        return jsonify({"success": False, "message": "No video file"})

    file = request.files['video']
    if file.filename == '':
        return jsonify({"success": False, "message": "No file selected"})

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Start processing in background
        global processing_thread
        if processing_thread is None or not processing_thread.is_alive():
            update_processing_status("uploading", 0, "Video uploaded, starting processing...")
            processing_thread = threading.Thread(target=process_video_async, args=(filepath,))
            processing_thread.start()

            return jsonify({"success": True, "message": "Video uploaded and processing started"})
        else:
            return jsonify({"success": False, "message": "Another video is currently being processed"})
    else:
        return jsonify({"success": False, "message": "Invalid file type"})

@app.route('/processing_status')
def get_processing_status():
    if 'user' not in session:
        return jsonify({"success": False, "message": "Not authenticated"})

    return jsonify(processing_status)

@app.route('/violation/<int:violation_id>')
def violation_detail(violation_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    violation = db_manager.get_violation_by_id(violation_id)
    if not violation:
        flash('Violation not found', 'error')
        return redirect(url_for('violations'))

    # Convert image blob to base64 for display
    image_base64 = None
    if violation[5]:  # Image blob
        image_base64 = db_manager.blob_to_base64(violation[5])

    return render_template('violation_detail.html', 
                         user=session['user'],
                         violation=violation,
                         image_base64=image_base64)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
