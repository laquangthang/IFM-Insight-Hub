"""
Script to clear all projects from the database
This will delete:
- All transcript segments
- All interview files
- All projects
"""
from database import SessionLocal
from models import Project, InterviewFile, TranscriptSegment
import os

def clear_all_projects():
    db = SessionLocal()
    try:
        # Count before deletion
        project_count = db.query(Project).count()
        file_count = db.query(InterviewFile).count()
        segment_count = db.query(TranscriptSegment).count()
        
        print(f"Current database state:")
        print(f"  Projects: {project_count}")
        print(f"  Files: {file_count}")
        print(f"  Transcript Segments: {segment_count}")
        
        if project_count == 0:
            print("\nNo projects to delete. Database is already empty.")
            return
        
        # Delete transcript segments first (foreign key to files)
        deleted_segments = db.query(TranscriptSegment).delete()
        print(f"\nDeleted {deleted_segments} transcript segments")
        
        # Delete interview files (foreign key to projects)
        # Also delete physical files
        files = db.query(InterviewFile).all()
        deleted_files = 0
        for file in files:
            # Delete physical files
            if file.file_path and os.path.exists(file.file_path):
                try:
                    os.remove(file.file_path)
                    print(f"  Deleted file: {file.file_path}")
                except Exception as e:
                    print(f"  Warning: Could not delete {file.file_path}: {e}")
            
            # Try to delete converted mp3
            if file.file_path:
                converted_path = file.file_path + ".converted.mp3"
                if os.path.exists(converted_path):
                    try:
                        os.remove(converted_path)
                        print(f"  Deleted converted file: {converted_path}")
                    except Exception as e:
                        print(f"  Warning: Could not delete {converted_path}: {e}")
            
            deleted_files += 1
        
        # Delete all files from database
        db.query(InterviewFile).delete()
        print(f"Deleted {deleted_files} interview files from database")
        
        # Delete all projects
        deleted_projects = db.query(Project).delete()
        print(f"Deleted {deleted_projects} projects")
        
        # Commit all changes
        db.commit()
        
        print(f"\nSuccessfully cleared all projects from database!")
        print(f"   - {deleted_projects} projects deleted")
        print(f"   - {deleted_files} files deleted")
        print(f"   - {deleted_segments} transcript segments deleted")
        
    except Exception as e:
        db.rollback()
        print(f"\nError clearing projects: {e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    import sys
    # Fix Unicode encoding for Windows console
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    
    print("=" * 60)
    print("IFM Insight Hub - Clear All Projects")
    print("=" * 60)
    
    # Check for --yes flag to skip confirmation
    auto_confirm = "--yes" in sys.argv or "-y" in sys.argv
    
    if not auto_confirm:
        try:
            confirm = input("\nWARNING: This will delete ALL projects, files, and transcripts!\nAre you sure? (yes/no): ")
        except EOFError:
            # Non-interactive mode, require --yes flag
            print("\nError: Cannot read input. Use --yes flag to confirm deletion.")
            print("Usage: python clear_projects.py --yes")
            sys.exit(1)
        
        if confirm.lower() != "yes":
            print("\nOperation cancelled.")
            sys.exit(0)
    
    clear_all_projects()

