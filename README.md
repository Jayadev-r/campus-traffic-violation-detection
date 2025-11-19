
# Traffic Violation Detection System

A web-based traffic violation detection system that uses YOLO models and face recognition to identify helmet violations in traffic videos and automatically notify relevant tutors via email.

## Features

- **Real-time Video Processing**: Upload and process traffic videos for violation detection
- **AI-Powered Detection**: Uses YOLOv8 for vehicle and person detection, specialized helmet detection model
- **Face Recognition**: Matches violators with student database using InsightFace
- **Automated Email Notifications**: Sends violation alerts to assigned tutors
- **Web Dashboard**: Modern, responsive web interface for managing violations, students, and email logs
- **Database Management**: SQLite database for storing violations, students, tutors, and email logs

## System Architecture

```
traffic_violation_detection/
├── backend/
│   ├── __init__.py          # Backend package initialization
│   ├── database.py          # Database operations and management
│   ├── detection.py         # YOLO detection and face recognition
│   └── emailer.py          # Email notification system
├── templates/
│   ├── base.html           # Base template with navigation
│   ├── login.html          # Teacher login page
│   ├── dashboard.html      # Main dashboard with statistics
│   ├── violations.html     # Violations listing and filtering
│   ├── students.html       # Student database management
│   ├── detection.html      # Video upload and processing
│   ├── email_logs.html     # Email notification logs
│   └── violation_detail.html # Detailed violation view
├── static/
│   ├── css/
│   │   └── styles.css      # Modern CSS with animations
│   └── js/
│       └── app.js          # Frontend JavaScript functionality
├── main.py                 # Flask application entry point
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Installation & Setup

### Prerequisites

1. **Python 3.8+** installed on your system
2. **YOLO Model Files**:
   - `yolov8n.pt` - Vehicle detection model
   - `best.pt` - Helmet detection model

   Place these files in your desired directory and update paths in `backend/detection.py`

### Installation Steps

1. **Extract the Project**:
   ```bash
   unzip traffic_violation_detection.zip
   cd traffic_violation_detection
   ```

2. **Create Virtual Environment** (Recommended):
   ```bash
   python -m venv venv

   # On Windows:
   venv\Scripts\activate

   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Update Model Paths**:
   Edit `backend/detection.py` and update the model paths:
   ```python
   self.vehicle_model_path = r"path/to/your/yolov8n.pt"
   self.helmet_model_path = r"path/to/your/best.pt"
   ```

5. **Run the Application**:
   ```bash
   python main.py
   ```

6. **Access the System**:
   Open your browser and go to: `http://localhost:5000`

## Usage

### Login
- **Email**: Any tutor email from the database (e.g., `john.smith@college.edu`)
- **Password**: `12345678`

### Dashboard
- View system statistics (violations, students, emails sent)
- Quick navigation to all system features
- Recent violations overview

### Detection Process
1. Navigate to the "Detection" tab
2. Upload a video file (MP4, AVI, MOV, MKV)
3. Click "Start Processing"
4. Monitor progress with real-time status updates
5. System will automatically:
   - Detect vehicles and persons
   - Identify helmet violations
   - Match faces with student database
   - Send email notifications to tutors
   - Log all activities

### Managing Data
- **Violations**: View, filter, and examine detailed violation records
- **Students**: Browse student database with filtering options
- **Email Logs**: Track all email notifications sent by the system

## Database Schema

### Tables

1. **tutors**
   - `tutor_id` (Primary Key)
   - `name`, `email`, `department`

2. **students**
   - `roll_no` (Primary Key)
   - `name`, `tutor_id`, `department`, `photo` (BLOB)

3. **violations**
   - `id` (Primary Key)
   - `violation_type`, `time`, `date`
   - `image` (BLOB), `face` (BLOB)
   - `student_name`, `confidence`

4. **email_logs**
   - `id` (Primary Key)
   - `student_name`, `roll_no`, `tutor_email`
   - `send_time`, `status`, `violation_ids`

## Technical Details

### AI Models Used

1. **YOLOv8n** (`yolov8n.pt`):
   - Vehicle and person detection
   - Confidence threshold: 0.35
   - Input resolution: 640x640

2. **Custom Helmet Detection Model** (`best.pt`):
   - Specialized for helmet violation detection
   - Confidence threshold: 0.25
   - Classes: "with helmet", "without helmet"

3. **InsightFace** (`buffalo_l`):
   - Face recognition and matching
   - Similarity threshold: 0.55
   - Feature extraction from detected faces

### Processing Workflow

1. **Frame Extraction**: Process every 50th frame from video
2. **Vehicle Detection**: Identify motorcycles and persons
3. **Association**: Match persons with motorcycles based on overlap
4. **Helmet Detection**: Check for helmet violations among riders
5. **Face Extraction**: Crop violator faces from frames
6. **Database Storage**: Save violation data with images
7. **Face Matching**: Compare with student database
8. **Email Notification**: Send alerts to assigned tutors

### Security Features

- Session-based authentication
- CSRF protection
- File upload validation
- SQL injection prevention
- Input sanitization

## Email Configuration

The system uses Gmail SMTP for sending notifications. Current configuration:
- **SMTP Server**: smtp.gmail.com:587
- **Authentication**: Gmail app password required
- **Current Credentials**: Pre-configured for demo (update in `backend/emailer.py`)

To use your own email:
1. Update `sender_email` and `sender_password` in `backend/emailer.py`
2. Enable 2-factor authentication on Gmail
3. Generate an app password for the application

## Customization

### Adding New Violation Types
1. Update the detection logic in `backend/detection.py`
2. Modify the database schema if needed
3. Update frontend filters in templates

### Changing Model Paths
Update the paths in `backend/detection.py`:
```python
self.vehicle_model_path = r"your/path/to/yolov8n.pt"
self.helmet_model_path = r"your/path/to/best.pt"
```

### Styling Modifications
- Edit `static/css/styles.css` for visual changes
- Templates use modern CSS Grid and Flexbox
- Responsive design works on mobile devices

## Troubleshooting

### Common Issues

1. **Model Loading Errors**:
   - Ensure model files exist at specified paths
   - Check file permissions
   - Verify CUDA availability for GPU acceleration

2. **Database Issues**:
   - Database is created automatically on first run
   - Check file write permissions in project directory

3. **Email Sending Failures**:
   - Verify SMTP credentials
   - Check internet connectivity
   - Enable "Less secure app access" or use app passwords

4. **Video Upload Problems**:
   - Ensure upload directory exists and is writable
   - Check file size limits
   - Verify video format compatibility

### Performance Optimization

- **GPU Acceleration**: Install CUDA-compatible PyTorch for faster processing
- **Frame Sampling**: Adjust frame sampling rate in detection.py (currently every 50th frame)
- **Model Optimization**: Use smaller models for faster inference
- **Database Indexing**: Add indexes for frequently queried fields

## License

This project is developed for educational and research purposes. Ensure you have proper licensing for all AI models used.

## Support

For technical support or questions:
1. Check the troubleshooting section
2. Review error logs in the console
3. Verify all dependencies are correctly installed
4. Ensure model files are accessible and valid

## Contributing

To contribute to this project:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

---

**Note**: This system is designed for educational purposes. For production use, implement additional security measures, error handling, and performance optimizations.
