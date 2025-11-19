
import cv2
import numpy as np
from ultralytics import YOLO
from insightface.app import FaceAnalysis
from datetime import datetime, timezone, timedelta
import warnings
import time

warnings.filterwarnings('ignore')

class ViolationDetector:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.vehicle_model_path = r"D:\Mini Project\Front\yolov8n.pt"
        self.helmet_model_path = r"D:\Mini Project\Front\best.pt"
        self.load_models()

    def load_models(self):
        """Load YOLO models and InsightFace"""
        try:
            self.vehicle_model = YOLO(self.vehicle_model_path)
            self.helmet_model = YOLO(self.helmet_model_path)

            # Initialize InsightFace
            self.face_app = FaceAnalysis(name="buffalo_l")
            self.face_app.prepare(ctx_id=0, det_size=(640, 640))

            return True
        except Exception as e:
            print(f"Error loading models: {e}")
            return False

    def process_video(self, video_path, progress_callback=None, status_callback=None):
        """Process video and detect violations"""
        try:
            if status_callback:
                status_callback("Loading models...")

            conn = self.db_manager.get_connection()
            cursor = conn.cursor()

            # Video Source
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                if status_callback:
                    status_callback("Error: Cannot open video file!")
                return False

            # Process video frames
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            violations_detected = 0

            # Process only a subset of frames to make it faster
            for frame_number in range(0, total_frames, 50):  # Every 50th frame
                cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
                ret, frame = cap.read()

                if not ret:
                    if status_callback:
                        status_callback(f"Error: Could not read frame {frame_number}")
                    continue

                # Create a copy for visualization
                visualization_frame = frame.copy()

                # Step 1: Detect motorcycles & persons
                vehicle_results = self.vehicle_model(frame, conf=0.35, imgsz=640)
                vehicle_preds = vehicle_results[0].boxes.data.cpu().numpy()

                motorcycles, persons = [], []
                for box in vehicle_preds:
                    x1, y1, x2, y2, conf, cls = map(int, box[:6])
                    class_id = int(cls)

                    if class_id == 3:  # Motorcycle
                        motorcycles.append((x1, y1, x2, y2))
                        visualization_frame = self.draw_boxes(visualization_frame, [(x1, y1, x2, y2)], "Motorcycle", (0, 0, 255))
                    elif class_id == 0:  # Person
                        persons.append((x1, y1, x2, y2))
                        visualization_frame = self.draw_boxes(visualization_frame, [(x1, y1, x2, y2)], "Person", (0, 255, 0))

                # Step 2: Associate riders with motorcycles
                motorcycle_riders = {m: [] for m in motorcycles}
                for px1, py1, px2, py2 in persons:
                    for mx1, my1, mx2, my2 in motorcycles:
                        if px1 < mx2 and px2 > mx1 and py1 < my2 and py2 > my1:  # Overlap check
                            motorcycle_riders[(mx1, my1, mx2, my2)].append((px1, py1, px2, py2))

                # Get current time and date
                now = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=5, minutes=30)))
                time_str = now.strftime("%H-%M-%S")
                date_str = now.strftime("%d-%m-%Y")

                # Step 3: Run helmet detection on valid riders
                helmet_results = self.helmet_model(frame, conf=0.25, imgsz=640)
                helmet_preds = helmet_results[0].boxes.data.cpu().numpy()

                for box in helmet_preds:
                    x1, y1, x2, y2, conf, cls = map(int, box[:6])
                    class_name = self.helmet_model.names[int(cls)]

                    if class_name == "without helmet":
                        # Mark helmet violation in magenta
                        visualization_frame = self.draw_boxes(visualization_frame, [(x1, y1, x2, y2)], "VIOLATION: No Helmet", (255, 0, 255))

                        # Crop the image of the person without helmet
                        violator_image = self.crop_image(frame, x1, y1, x2, y2)

                        for motorcycle, riders in motorcycle_riders.items():
                            for rx1, ry1, rx2, ry2 in riders:
                                if x1 < rx2 and x2 > rx1 and y1 < ry2 and y2 > ry1:  # Ensure it's a rider
                                    if status_callback:
                                        status_callback(f"Helmet violation detected on Frame {frame_number}!")

                                    # Convert to blobs
                                    image_blob = self.db_manager.convert_image_to_blob(frame)
                                    face_blob = self.db_manager.convert_image_to_blob(violator_image)

                                    cursor.execute("INSERT INTO violations (violation_type, time, date, image, face, student_name) VALUES (?, ?, ?, ?, ?, ?)",
                                                   ("Without Helmet", time_str, date_str, image_blob, face_blob, "Unknown"))
                                    conn.commit()
                                    violations_detected += 1

                # Update progress
                if progress_callback:
                    progress = int((frame_number / total_frames) * 100)
                    progress_callback(progress)

                # Sleep briefly to allow UI updates
                time.sleep(0.01)

            # Done processing, now match faces and send emails
            if status_callback:
                status_callback("Processing face recognition and preparing emails...")

            self.match_faces_and_send_emails(conn, status_callback)

            cap.release()
            conn.close()

            if status_callback:
                status_callback(f"Video processing completed. {violations_detected} violations detected.")

            return True

        except Exception as e:
            if status_callback:
                status_callback(f"Error: {str(e)}")
            return False

    def crop_image(self, frame, x1, y1, x2, y2, padding=10):
        """Crop image with padding and ensure coordinates are within frame bounds"""
        height, width = frame.shape[:2]

        # Add padding but ensure within frame bounds
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(width, x2 + padding)
        y2 = min(height, y2 + padding)

        return frame[y1:y2, x1:x2]

    def draw_boxes(self, frame, boxes, label, color):
        """Draw bounding boxes with labels on the frame"""
        for box in boxes:
            if len(box) == 4:  # Simple box coordinates
                x1, y1, x2, y2 = box
            else:  # Full prediction with confidence and class
                x1, y1, x2, y2 = box[:4]

            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)

            # Draw rectangle
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            # Draw label background
            text_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
            cv2.rectangle(frame, (x1, y1 - text_size[1] - 10), (x1 + text_size[0] + 10, y1), color, -1)

            # Draw label text
            cv2.putText(frame, label, (x1 + 5, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        return frame

    def cosine_similarity(self, vec1, vec2):
        """Calculate cosine similarity between two vectors"""
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

    def match_faces_and_send_emails(self, conn, status_callback=None):
        """Match faces in violations with student database and send emails"""
        cursor = conn.cursor()

        # Fetch all student records
        cursor.execute("SELECT roll_no, name, photo FROM students")
        students = cursor.fetchall()

        # Load student images and encode faces
        student_encodings = {}
        for roll_no, name, photo_blob in students:
            if photo_blob:
                if status_callback:
                    status_callback(f"Processing student: {name}")

                nparr = np.frombuffer(photo_blob, np.uint8)
                student_image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                faces = self.face_app.get(student_image)

                if faces:
                    student_encodings[roll_no] = (name, faces[0].embedding)

        # Fetch all violation records
        cursor.execute("SELECT id, face, image, violation_type, time FROM violations WHERE face IS NOT NULL")
        violations = cursor.fetchall()

        # Dictionary to store violations per student
        student_violations = {}

        for violation_id, face_blob, frame_blob, violation_type, time in violations:
            if face_blob and frame_blob:
                # Convert BLOBs to images
                face_image = cv2.imdecode(np.frombuffer(face_blob, np.uint8), cv2.IMREAD_COLOR)
                frame_image = cv2.imdecode(np.frombuffer(frame_blob, np.uint8), cv2.IMREAD_COLOR)

                faces = self.face_app.get(face_image)

                if faces:
                    violation_encoding = faces[0].embedding

                    for roll_no, (student_name, student_encoding) in student_encodings.items():
                        similarity = self.cosine_similarity(student_encoding, violation_encoding)

                        if similarity > 0.55:
                            # Update the violations table with matched student name
                            cursor.execute("UPDATE violations SET student_name = ? WHERE id = ?", (student_name, violation_id))
                            conn.commit()

                            if roll_no not in student_violations:
                                student_violations[roll_no] = {"name": student_name, "violations": [], "frame": frame_image}

                            student_violations[roll_no]["violations"].append((violation_type, time, violation_id))
                            break  # Stop checking once a match is found

        # Send emails with grouped violations
        from .emailer import EmailSender
        email_sender = EmailSender(self.db_manager)

        for roll_no, data in student_violations.items():
            cursor.execute("SELECT tutors.email FROM tutors JOIN students ON students.tutor_id = tutors.tutor_id WHERE students.roll_no = ?", (roll_no,))
            tutor_result = cursor.fetchone()

            if tutor_result:
                tutor_email = tutor_result[0]
                if status_callback:
                    status_callback(f"Sending email to {tutor_email} for student {data['name']}")

                email_sender.send_violation_email(tutor_email, data["name"], roll_no, data["violations"], data["frame"])
