from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Boolean, Float
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    files = relationship("InterviewFile", back_populates="project")

class InterviewFile(Base):
    __tablename__ = "interview_files"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    filename = Column(String)
    file_path = Column(String)
    status = Column(String, default="uploading") # uploading, processing, done, failed
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Metadata for insights
    summary = Column(Text, nullable=True)
    key_insights = Column(Text, nullable=True)
    sentiment_analysis = Column(Text, nullable=True)

    project = relationship("Project", back_populates="files")
    transcript_segments = relationship("TranscriptSegment", back_populates="file")

class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"

    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("interview_files.id"))
    speaker_label = Column(String) # Mod, Resp
    start_time = Column(Float)
    end_time = Column(Float)
    text_content = Column(Text)
    is_edited = Column(Boolean, default=False)

    file = relationship("InterviewFile", back_populates="transcript_segments")
