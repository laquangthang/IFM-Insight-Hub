"""
Script to fix incorrect speaker labels (Mod/Resp) in database using context-aware diarization.
This script re-processes existing transcript segments to correct swapped or incorrect speaker assignments.
"""

import os
import sys
import json
import argparse
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from models import InterviewFile, TranscriptSegment
from dotenv import load_dotenv
from google import genai

# Configure stdout for UTF-8
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

# Database configuration
SQLALCHEMY_DATABASE_URL = "sqlite:///./ifm.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    print("ERROR: GEMINI_API_KEY not found in .env file")
    sys.exit(1)

# MASTER PROMPT: Context-aware diarization with flow analysis
DIARIZATION_FIX_PROMPT = """Bạn là Chuyên gia Ngôn ngữ học Tiếng Việt chuyên về phân tích hội thoại Phỏng vấn sâu (In-depth Interview).

Nhiệm vụ của bạn là gán lại nhãn người nói (Speaker Diarization) cho đúng vai: "Mod" (Phỏng vấn viên) và "Resp" (Đáp viên).

DỮ LIỆU HIỆN TẠI ĐANG BỊ GÁN SAI VAI. HÃY SUY LUẬN LẠI DỰA TRÊN CÁC LUẬT SAU:

LUẬT 1: NHẬN DIỆN QUA MỤC ĐÍCH CÂU NÓI (INTENT)
- **MOD (Phỏng vấn viên)**: Luôn là người **ĐẶT CÂU HỎI** hoặc **DẪN DẮT**.
  - Từ khóa nhận diện: "Tại sao?", "Như thế nào?", "Hả anh/chị?", "Còn gì nữa không?", "Thế ạ?", "Dạ vâng", "Điều gì...", "Có điểm gì hả anh?"
  - Hành vi: Đào sâu vấn đề (Probing), hỏi xác nhận lại ("Ý anh là...?").
  - Câu kết thúc bằng dấu hỏi (?) → CHẮC CHẮN LÀ MOD

- **RESP (Đáp viên)**: Luôn là người **CUNG CẤP THÔNG TIN** hoặc **ĐÁNH GIÁ**.
  - Từ khóa nhận diện: "Thấy...", "Nghĩ là...", "Bởi vì...", "Không", "Có", "Nhân viên...", "Sản phẩm...", "Em thấy..."
  - Hành vi: Đưa ra nhận xét, kể lại trải nghiệm, trả lời Có/Không.
  - Câu trả lời ngắn: "Không.", "Có.", "Vâng." → CHẮC CHẮN LÀ RESP

LUẬT 2: SỬA LỖI "LOẠN NHỊP" (CONTEXT FLOW)
- Trong phỏng vấn, cấu trúc thường là: Mod Hỏi -> Resp Trả lời -> Mod Hỏi tiếp -> Resp Trả lời.
- Nếu thấy một câu hỏi ngắn ("Có điểm gì hả anh?") đi ngay sau một câu hỏi dài, đó vẫn là **Mod** (Mod đang hỏi dồn/làm rõ).
- Nếu thấy câu "Không." đứng sau câu "Còn gì nữa không?", thì "Không" chắc chắn là **Resp**.

VÍ DỤ SỬA LỖI (FEW-SHOT):
Input Sai:
[
  {"index": 0, "speaker": "Resp", "text": "Có điểm gì hả anh?"},  <-- SAI, đây là câu hỏi
  {"index": 1, "speaker": "Mod", "text": "Nhân viên bên này biết đổi người..."}, <-- SAI, đây là nhận xét
  {"index": 2, "speaker": "Resp", "text": "Còn gì nữa không ạ?"}, <-- SAI, đây là câu hỏi
  {"index": 3, "speaker": "Mod", "text": "Không."} <-- SAI, đây là câu trả lời
]

Output Đúng (Bạn phải trả về thế này):
[
  {"index": 0, "speaker": "Mod", "text": "Có điểm gì hả anh?"},
  {"index": 1, "speaker": "Resp", "text": "Nhân viên bên này biết đổi người, nói chuyện với người khác."},
  {"index": 2, "speaker": "Mod", "text": "Còn gì nữa không ạ?"},
  {"index": 3, "speaker": "Resp", "text": "Không."}
]

YÊU CẦU OUTPUT:
- Chỉ trả về JSON Array đã sửa lại vai (speaker) chính xác
- Giữ nguyên index và text
- Format: [{"index": 0, "speaker": "Mod"}, {"index": 1, "speaker": "Resp"}, ...]
- Phân tích KỸ LƯỠNG dựa trên LUẬT 1 và LUẬT 2
- Sửa TẤT CẢ các lỗi gán sai vai

OUTPUT STRICT JSON ONLY. NO MARKDOWN."""


def fix_diarization_for_file(file_id: int, dry_run: bool = False):
    """
    Fix speaker labels for a specific file using context-aware diarization.
    
    Args:
        file_id: ID of the file to fix
        dry_run: If True, only show what would be changed without updating database
    """
    db = SessionLocal()
    try:
        # Check if file exists
        file_record = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
        if not file_record:
            print(f"❌ File ID {file_id} not found in database")
            return False
        
        print(f"📁 Processing file: {file_record.filename} (ID: {file_id})")
        
        # Fetch all transcript segments
        segments = db.query(TranscriptSegment).filter(
            TranscriptSegment.file_id == file_id
        ).order_by(TranscriptSegment.start_time).all()
        
        if not segments:
            print(f"⚠️  No transcript segments found for file ID {file_id}")
            return False
        
        print(f"📝 Found {len(segments)} transcript segments")
        
        # Prepare segments for Gemini
        segments_data = [
            {
                "index": i,
                "speaker": seg.speaker_label,
                "text": seg.text_content,
                "start": seg.start_time,
                "end": seg.end_time
            }
            for i, seg in enumerate(segments)
        ]
        
        segments_json = json.dumps(segments_data, ensure_ascii=False, indent=2)
        
        # Create full prompt
        full_prompt = f"""{DIARIZATION_FIX_PROMPT}

CÁC ĐOẠN CẦN PHÂN TÍCH VÀ SỬA:
{segments_json}"""
        
        print("🤖 Sending to Gemini for correction...")
        
        # Call Gemini API (using new SDK like in tasks.py)
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=full_prompt
        )
        
        text_resp = response.text.strip()
        
        # Clean markdown
        if text_resp.startswith("```json"):
            text_resp = text_resp[7:]
        elif text_resp.startswith("```"):
            text_resp = text_resp[3:]
        if text_resp.endswith("```"):
            text_resp = text_resp[:-3]
        
        # Parse corrected assignments
        corrected_segments = json.loads(text_resp.strip())
        
        # Create mapping from index to corrected speaker
        index_to_speaker = {item.get('index'): item.get('speaker') for item in corrected_segments}
        
        # Count changes
        changes = []
        for i, seg in enumerate(segments):
            original_speaker = seg.speaker_label
            corrected_speaker = index_to_speaker.get(i, original_speaker)
            
            if original_speaker != corrected_speaker:
                changes.append({
                    "index": i,
                    "text": seg.text_content[:50] + "..." if len(seg.text_content) > 50 else seg.text_content,
                    "original": original_speaker,
                    "corrected": corrected_speaker
                })
        
        if not changes:
            print("✅ No changes needed - speaker labels are already correct!")
            return True
        
        print(f"\n📊 Found {len(changes)} segments to correct:")
        for change in changes[:10]:  # Show first 10 changes
            print(f"  [{change['index']}] {change['original']} → {change['corrected']}: {change['text']}")
        if len(changes) > 10:
            print(f"  ... and {len(changes) - 10} more changes")
        
        if dry_run:
            print("\n🔍 DRY RUN MODE - No changes will be saved to database")
            return True
        
        # Apply corrections to database
        print("\n💾 Applying corrections to database...")
        for i, seg in enumerate(segments):
            corrected_speaker = index_to_speaker.get(i, seg.speaker_label)
            if seg.speaker_label != corrected_speaker:
                seg.speaker_label = corrected_speaker
        
        db.commit()
        print(f"✅ Successfully corrected {len(changes)} speaker labels!")
        return True
        
    except Exception as e:
        db.rollback()
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description="Fix incorrect speaker labels (Mod/Resp) in database using context-aware diarization"
    )
    parser.add_argument(
        "--file_id",
        type=int,
        required=True,
        help="ID of the file to fix"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be changed without updating database"
    )
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("IFM Insight Hub - Fix Speaker Diarization".center(60))
    print("=" * 60)
    print()
    
    success = fix_diarization_for_file(args.file_id, dry_run=args.dry_run)
    
    if success:
        print("\n✅ Process completed successfully!")
    else:
        print("\n❌ Process failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()

