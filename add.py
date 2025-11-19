import sqlite3

def convert_to_binary(filename):
    """Convert image file to binary data."""
    with open(filename, 'rb') as file:
        blob_data = file.read()
    return blob_data

def add_student(roll_no, name, photo_path, age, gender, department, tutor_id):
    try:
        # Connect to database (replace with your DB path)
        conn = sqlite3.connect(r"D:\Mini Project\traffic_violation_detection\violations.db")
        cursor = conn.cursor()

        # Convert photo to binary
        photo_blob = convert_to_binary(photo_path)

        # Insert student record
        cursor.execute("""
            INSERT INTO students (roll_no, name, photo, age, gender, department, tutor_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (roll_no, name, photo_blob, age, gender, department, tutor_id))

        conn.commit()
        print("✅ Student added successfully (with photo as BLOB)")

    except sqlite3.Error as e:
        print("❌ Error while inserting student:", e)

    finally:
        conn.close()


# Example usage
if __name__ == "__main__":
    add_student(
        roll_no="5",
        name="Siju",
        photo_path=r"C:\Users\DELL\OneDrive\Attachments\Desktop\Siju.jpg",   # path to student photo
        age=21,
        gender="Male",
        department="CS",
        tutor_id="2"
    )
