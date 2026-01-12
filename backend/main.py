from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List
import shutil
import os
import uuid

from database import engine, Base, get_db
from models import Project, InterviewFile, TranscriptSegment
from tasks import process_file_pipeline
from export_service import generate_docx_stream

app = FastAPI(title="IFM Insight Hub API")

# Create tables
Base.metadata.create_all(bind=engine)

@app.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "IFM Insight Hub API"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure uploads directory exists
UPLOAD_DIR = "uploads"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# Mount uploads directory to /uploads
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

@app.post("/projects/")
def create_project(name: str = Form(...), db: Session = Depends(get_db)):
    project = Project(name=name)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@app.get("/projects/")
def get_projects(db: Session = Depends(get_db)):
    return db.query(Project).all()

@app.get("/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {
        "id": project.id,
        "name": project.name,
        "files": project.files
    }

@app.post("/upload/{project_id}")
async def upload_file(project_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    import time
    from datetime import datetime
    
    upload_start = time.time()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Validate file type
    allowed = [".mp3", ".wav", ".m4a", ".mp4", ".mov", ".avi"]
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail="Invalid file type")

    # Log upload start
    file_size = 0
    print(f"[{timestamp}] [UPLOAD] Starting upload: {file.filename} (Project: {project_id})")

    # Save file
    file_id = str(uuid.uuid4())
    safe_filename = f"{file_id}{ext}"
    file_path = os.path.join(UPLOAD_DIR, safe_filename)
    
    uploaded_bytes = 0
    with open(file_path, "wb") as buffer:
        while True:
            chunk = await file.read(8192)  # Read in 8KB chunks
            if not chunk:
                break
            buffer.write(chunk)
            uploaded_bytes += len(chunk)
    
    file_size = os.path.getsize(file_path)
    upload_duration = time.time() - upload_start
    
    def format_size(size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"
    
    upload_speed = file_size / upload_duration if upload_duration > 0 else 0
    print(f"[{timestamp}] [UPLOAD] Upload completed: {file.filename}")
    print(f"[{timestamp}] [UPLOAD] File size: {format_size(file_size)} | Duration: {upload_duration:.2f}s | Speed: {format_size(upload_speed)}/s")

    # Create DB Record
    db_file = InterviewFile(
        project_id=project_id,
        filename=file.filename,
        file_path=file_path,
        status="uploading"
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    # Don't auto-trigger processing - user will click "Process" button
    # process_file_pipeline.delay(db_file.id)

    return db_file

@app.get("/files/{file_id}")
def get_file_details(file_id: int, db: Session = Depends(get_db)):
    file = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    segments = db.query(TranscriptSegment).filter(TranscriptSegment.file_id == file_id).order_by(TranscriptSegment.start_time).all()
    
    return {
        "metadata": file,
        "transcript": segments
    }

@app.put("/transcript/{segment_id}")
def update_segment(segment_id: int, text: str = Form(...), speaker: str = Form(...), db: Session = Depends(get_db)):
    seg = db.query(TranscriptSegment).filter(TranscriptSegment.id == segment_id).first()
    if not seg:
        raise HTTPException(status_code=404, detail="Segment not found")
    
    seg.text_content = text
    seg.speaker_label = speaker
    seg.is_edited = True
    db.commit()
    return {"status": "updated"}

@app.get("/export/{file_id}")
def export_file(file_id: int, db: Session = Depends(get_db)):
    file = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
        
    return generate_docx_stream(file, db)

@app.delete("/files/{file_id}")
def delete_file(file_id: int, db: Session = Depends(get_db)):
    file = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Delete physical files
    if file.file_path and os.path.exists(file.file_path):
        try:
            os.remove(file.file_path)
            # Also try to remove the converted mp3 if it exists
            converted_path = file.file_path + ".converted.mp3"
            if os.path.exists(converted_path):
                os.remove(converted_path)
        except Exception as e:
            print(f"Error deleting file: {e}")

    db.delete(file)
    db.commit()
    return {"status": "deleted"}

@app.post("/files/{file_id}/process")
def process_file(file_id: int, db: Session = Depends(get_db)):
    """Manually trigger processing for an uploaded file"""
    file = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    # Check if file is already processing or done
    if file.status in ["processing_audio", "transcribing", "diarizing", "analyzing_insights"]:
        raise HTTPException(status_code=400, detail="File is already being processed")
    
    if file.status == "done":
        raise HTTPException(status_code=400, detail="File has already been processed")
    
    if file.status == "failed":
        # Allow retry for failed files
        file.status = "uploading"
        db.commit()
    
    # Trigger Celery Task
    process_file_pipeline.delay(file_id)
    
    # Update status to indicate processing started
    file.status = "processing_audio"
    db.commit()
    
    return {"status": "processing_started", "message": "File processing has been started"}

@app.get("/export/json/{file_id}")
def export_json(file_id: int, db: Session = Depends(get_db)):
    file = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    
    segments = db.query(TranscriptSegment).filter(TranscriptSegment.file_id == file_id).order_by(TranscriptSegment.start_time).all()
    
    data = {
        "filename": file.filename,
        "status": file.status,
        "created_at": str(file.created_at),
        "insights": {
            "summary": file.summary,
            "key_insights": file.key_insights,
            "sentiment": file.sentiment_analysis
        },
        "transcript": [
            {
                "speaker": s.speaker_label,
                "text": s.text_content,
                "start": s.start_time,
                "end": s.end_time
            }
            for s in segments
        ]
    }
    
    from fastapi.responses import JSONResponse
    return JSONResponse(
        content=data,
        headers={"Content-Disposition": f"attachment; filename=gemini_result_{file.id}.json"}
    )
