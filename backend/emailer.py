
import smtplib
import os
import cv2
import tempfile
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage

class EmailSender:
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.sender_email = "s6aidsminiproject@gmail.com"
        self.sender_password = "lfis audy vult qrhu"
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587

    def send_violation_email(self, to_email, student_name, roll_no, violations, image_frame):
        """Send email notification about violations"""
        msg = MIMEMultipart()
        msg["From"] = self.sender_email
        msg["To"] = to_email
        msg["Subject"] = f"Violation Alert: {student_name} ({roll_no})"

        body = f'''
Dear Tutor,

Multiple violations have been detected for your student:

- Student Name: {student_name}
- Roll No: {roll_no}

Violations:
'''

        for violation in violations:
            body += f"- {violation[0]} (Time: {violation[1]})\n"

        body += "\nPlease take necessary action.\n\nRegards,\nViolation Detection System"

        msg.attach(MIMEText(body, "plain"))

        try:
            # Create a temporary image file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
                image_path = temp_file.name
                cv2.imwrite(image_path, image_frame)

            # Attach image
            with open(image_path, "rb") as img_file:
                img = MIMEImage(img_file.read(), name=os.path.basename(image_path))
                msg.attach(img)

            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)
            server.sendmail(self.sender_email, to_email, msg.as_string())
            server.quit()

            # Clean up temporary file
            os.unlink(image_path)

            # Log the email in the database
            self.log_email(student_name, roll_no, to_email, "Sent", violations)

            return True

        except Exception as e:
            # Log the failed email attempt
            self.log_email(student_name, roll_no, to_email, "Failed", violations)
            print(f"Failed to send email: {e}")
            return False

    def log_email(self, student_name, roll_no, tutor_email, status, violations):
        """Log email attempt in the database"""
        conn = self.db_manager.get_connection()
        cursor = conn.cursor()

        violation_ids = ",".join([str(v[2]) for v in violations])
        cursor.execute('''
            INSERT INTO email_logs (student_name, roll_no, tutor_email, status, violation_ids)
            VALUES (?, ?, ?, ?, ?)
        ''', (student_name, roll_no, tutor_email, status, violation_ids))

        conn.commit()
        conn.close()
