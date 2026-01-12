import sqlite3
import os

DB_PATH = "ifm.db"

def check_schema():
    if not os.path.exists(DB_PATH):
        print("Database file does not exist.")
        return

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Get columns for interview_files
        cursor.execute("PRAGMA table_info(interview_files)")
        columns = [info[1] for info in cursor.fetchall()]
        
        print(f"Columns in interview_files: {columns}")
        
        if "error_message" in columns:
            print("Schema is UP TO DATE.")
        else:
            print("Schema is OUTDATED (Missing error_message).")
            
        conn.close()
    except Exception as e:
        print(f"Error checking schema: {e}")

if __name__ == "__main__":
    check_schema()
