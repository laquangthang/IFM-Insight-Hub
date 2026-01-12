from docx import Document
from docx.shared import Inches
from io import BytesIO
from fastapi.responses import StreamingResponse
from models import InterviewFile, TranscriptSegment
from sqlalchemy.orm import Session

def generate_docx_stream(file: InterviewFile, db: Session):
    document = Document()
    
    document.add_heading(f'Project: {file.project.name if file.project else "Unknown"}', 0)
    document.add_heading(f'File: {file.filename}', level=1)
    document.add_paragraph(f'Status: {file.status}')
    
    if file.summary:
        document.add_heading('Summary', level=2)
        document.add_paragraph(file.summary)
        
    if file.key_insights:
        document.add_heading('Key Insights', level=2)
        document.add_paragraph(str(file.key_insights))

    document.add_heading('Transcript', level=2)
    
    table = document.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = 'Speaker'
    hdr_cells[1].text = 'Content'
    
    segments = db.query(TranscriptSegment).filter(TranscriptSegment.file_id == file.id).order_by(TranscriptSegment.start_time).all()
    
    for seg in segments:
        row_cells = table.add_row().cells
        # Make Speaker bold
        row_cells[0].text = seg.speaker_label if seg.speaker_label else "Unknown"
        row_cells[0].paragraphs[0].runs[0].bold = True
        
        row_cells[1].text = seg.text_content

    # Save to memory
    file_stream = BytesIO()
    document.save(file_stream)
    file_stream.seek(0)
    
    return StreamingResponse(
        file_stream, 
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f"attachment; filename=transcript_{file.id}.docx"}
    )
