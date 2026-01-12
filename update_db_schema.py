import sqlite3

DB_PATH = "backend/ifm.db"

def upgrade_schema():
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if column exists first
        cursor.execute("PRAGMA table_info(interview_files)")
        columns = [info[1] for info in cursor.fetchall()]
        
        if "error_message" in columns:
            print("Column 'error_message' already exists.")
        else:
            print("Adding 'error_message' column...")
            cursor.execute("ALTER TABLE interview_files ADD COLUMN error_message TEXT")
            conn.commit()
            print("Schema updated successfully.")
            
        conn.close()
    except Exception as e:
        print(f"Failed to update schema: {e}")

if __name__ == "__main__":
    upgrade_schema()
