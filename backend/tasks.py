import os
import json
import ffmpeg
import openai
from google import genai
from celery_worker import celery_app
from database import SessionLocal
from models import InterviewFile, TranscriptSegment
from sqlalchemy.orm import Session
from dotenv import load_dotenv
import traceback
import time
from datetime import datetime

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

openai.api_key = OPENAI_API_KEY
# New SDK does not use global configure usually, we instantiate Client.

def format_size(size_bytes):
    """Format file size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"

def log_step(step_name: str, file_id: int, message: str, duration: float = None, extra: dict = None):
    """Centralized logging function"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] [File {file_id}] [{step_name}] {message}"
    if duration is not None:
        log_msg += f" (Duration: {duration:.2f}s)"
    if extra:
        log_msg += f" | Extra: {json.dumps(extra)}"
    print(log_msg)

def update_file_status(file_id: int, status: str, error_message: str = None):
    db: Session = SessionLocal()
    try:
        file_record = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
        if file_record:
            file_record.status = status
            if error_message:
                file_record.error_message = error_message
            db.commit()
            log_step("STATUS_UPDATE", file_id, f"Status changed to: {status}")
    finally:
        db.close()

def refine_text_accuracy_only(segments, file_id: int = 0):
    """
    Refine text with Gemini - Improve quality while preserving content and meaning.
    Allows: spelling fixes, minor grammar corrections, punctuation normalization, adding missing words.
    Prohibits: content changes, paraphrasing, removing important information.
    Optimized for ACCURACY: Smaller chunks (20 segments) for better quality and attention to detail.
    """
    log_step("GEMINI_TEXT_REFINE", file_id, "Refining text quality with maximum accuracy (spelling, grammar, punctuation, completeness) (Model: gemini-2.5-flash)")
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Process in smaller chunks for better accuracy and quality
    # Smaller chunks allow AI to focus better on each segment
    CHUNK_SIZE = 20  # Process 20 segments at a time for better accuracy
    refined_segments = []
    
    for chunk_idx in range(0, len(segments), CHUNK_SIZE):
        chunk = segments[chunk_idx:chunk_idx + CHUNK_SIZE]
        chunk_start = time.time()
        
        # Prepare segments for processing
        segments_json = json.dumps([
            {
                "text": seg.get('text', ''),
                "start": seg.get('start', 0),
                "end": seg.get('end', 0),
                "speaker": seg.get('speaker', 'Unknown')
            }
            for seg in chunk
        ], ensure_ascii=False, indent=2)
        
        prompt = f"""Bạn là AI chuyên cải thiện chất lượng transcript phỏng vấn nghiên cứu thị trường tiếng Việt.

NHIỆM VỤ - ƯU TIÊN ĐỘ CHÍNH XÁC TỐI ĐA:
Cải thiện transcript từ speech-to-text bằng cách:
1. Sửa lỗi chính tả và lỗi đánh máy (QUAN TRỌNG: sửa TẤT CẢ lỗi có thể phát hiện, không bỏ sót)
2. Sửa lỗi ngữ pháp nhỏ (ví dụ: "em thấy nó là tốt" → "em thấy nó tốt")
3. Chuẩn hóa dấu câu cơ bản (thêm dấu chấm, phẩy khi cần để dễ đọc)
4. Sửa từ bị nhầm do phát âm (ví dụ: "thương hiệu" bị nhầm thành từ khác)
5. Bổ sung từ bị thiếu nếu rõ ràng từ ngữ cảnh (QUAN TRỌNG: bổ sung TÍCH CỰC để câu đầy đủ)
6. Sửa lỗi từ vựng do speech-to-text (ví dụ: "nghiên cứu" bị nhầm thành "nghien cứu")

QUY TẮC QUAN TRỌNG - PHẢI TUÂN THỦ:
✅ ĐƯỢC PHÉP (ƯU TIÊN ĐỘ CHÍNH XÁC):
- Sửa TẤT CẢ lỗi chính tả có thể phát hiện (không bỏ sót, phân tích kỹ từng câu)
- Sửa lỗi ngữ pháp nhỏ (bỏ từ thừa, thêm từ thiếu rõ ràng)
- Chuẩn hóa dấu câu cơ bản
- Sửa từ bị nhầm do phát âm (nếu chắc chắn)
- Bổ sung từ bị thiếu TÍCH CỰC nếu ngữ cảnh rõ ràng (ví dụ: "em thấy tốt" → "em thấy nó tốt")
- Phân tích KỸ LƯỠNG từng câu để phát hiện mọi lỗi
- Giữ nguyên ý nghĩa và nội dung

❌ KHÔNG ĐƯỢC:
- Thay đổi ý nghĩa hoặc nội dung
- Paraphrase (diễn đạt lại) câu
- Rút ngắn câu một cách tùy tiện
- Xóa thông tin quan trọng
- Thay đổi cách nói tự nhiên thành cách nói "văn chương"
- Bỏ các từ đệm quan trọng ("ừm", "à", "ờ" - chỉ bỏ nếu thực sự thừa)

NGUYÊN TẮC - ƯU TIÊN ĐỘ CHÍNH XÁC:
- Ưu tiên số 1: Độ chính xác và đầy đủ của nội dung
- Ưu tiên số 2: Giữ nguyên ý nghĩa và cách nói tự nhiên
- Ưu tiên số 3: Cải thiện chất lượng văn bản để dễ đọc
- Mục tiêu: Transcript CHÍNH XÁC, ĐẦY ĐỦ, dễ đọc và phản ánh đúng những gì được nói

LƯU Ý QUAN TRỌNG:
- Phân tích KỸ LƯỠNG từng câu để phát hiện lỗi
- Bổ sung từ thiếu một cách TÍCH CỰC nếu ngữ cảnh rõ ràng
- Sửa TẤT CẢ lỗi có thể phát hiện, không bỏ sót

VÍ DỤ:
✅ "nghien cứu" → "nghiên cứu" (sửa chính tả)
✅ "em thấy nó là tốt" → "em thấy nó tốt" (bỏ từ thừa)
✅ "thương hiệu em thấy là" → "thương hiệu, em thấy là" (thêm dấu phẩy)
✅ "em thấy tốt" → "em thấy nó tốt" (bổ sung từ thiếu nếu ngữ cảnh rõ)
❌ "em thấy là tốt" → "em thấy tốt" (KHÔNG được bỏ "là" nếu là cách nói tự nhiên)
❌ "rất là tốt" → "rất tốt" (KHÔNG được rút ngắn nếu là cách nói tự nhiên)

INPUT (JSON):
{segments_json}

        OUTPUT FORMAT:
Trả về JSON list với text đã được cải thiện (nếu có lỗi hoặc thiếu).
Giữ nguyên speaker, start, end.
Nếu không có lỗi, vẫn có thể cải thiện nhỏ về ngữ pháp/dấu câu/bổ sung từ thiếu.

OUTPUT STRICT JSON ONLY. NO MARKDOWN."""

        try:
            api_start = time.time()
            # Add small delay between requests to respect rate limits (RPM: 5)
            if chunk_idx > 0:
                time.sleep(12)  # Wait 12 seconds between requests (5 RPM = 1 request per 12 seconds)
            
            response = client.models.generate_content(
                model="gemini-2.5-flash", 
                contents=prompt
            )
            api_duration = time.time() - api_start
            log_step("GEMINI_TEXT_REFINE_API", file_id, f"Text refine API call completed (chunk {chunk_idx//CHUNK_SIZE + 1})", api_duration)
            
            text_resp = response.text.strip()
            
            # Clean markdown
            if text_resp.startswith("```json"):
                text_resp = text_resp[7:]
            elif text_resp.startswith("```"):
                text_resp = text_resp[3:]
            if text_resp.endswith("```"):
                text_resp = text_resp[:-3]
            
            chunk_result = json.loads(text_resp.strip())
            
            # CRITICAL: Merge refined text with original segment metadata (speaker, start, end)
            # This ensures speaker labels and timestamps are NEVER lost
            merged_segments = []
            for i, original in enumerate(chunk):
                # Get refined text from result (if available)
                refined = chunk_result[i] if i < len(chunk_result) else {}
                refined_text = refined.get('text', original.get('text', ''))
                
                # Verify: check if length changed significantly (allow more flexibility for improvements)
                # Allow up to 20% change (increased from 10%) to allow for reasonable improvements
                orig_len = len(original.get('text', ''))
                ref_len = len(refined_text)
                
                # Allow changes up to 20% - this allows for adding punctuation, fixing grammar
                # But reject if change is too drastic (likely content was altered)
                if abs(orig_len - ref_len) > orig_len * 0.2:  # More than 20% change - too drastic
                    log_step("GEMINI_TEXT_REFINE_WARNING", file_id, 
                           f"Segment {chunk_idx + i} length changed too much: {orig_len} → {ref_len} ({abs(orig_len - ref_len)/orig_len*100:.1f}%). Using original.")
                    final_text = original.get('text', '')  # Revert to original
                elif abs(orig_len - ref_len) > orig_len * 0.15:  # 15-20% change - log warning but keep
                    log_step("GEMINI_TEXT_REFINE_INFO", file_id, 
                           f"Segment {chunk_idx + i} length changed moderately: {orig_len} → {ref_len} ({abs(orig_len - ref_len)/orig_len*100:.1f}%). Keeping refined version.")
                    final_text = refined_text
                else:
                    final_text = refined_text
                
                # CRITICAL: Always preserve speaker, start, end from original segment
                # Only update the text field
                merged_segments.append({
                    "text": final_text,
                    "speaker": original.get('speaker', 'Unknown'),  # PRESERVE speaker from original
                    "start": original.get('start', 0.0),  # PRESERVE start from original
                    "end": original.get('end', 0.0)  # PRESERVE end from original
                })
            
            refined_segments.extend(merged_segments)
            chunk_duration = time.time() - chunk_start
            log_step("GEMINI_TEXT_REFINE_CHUNK", file_id, f"Chunk {chunk_idx//CHUNK_SIZE + 1} completed", chunk_duration, {
                "segments_processed": len(chunk_result)
            })
            
        except Exception as e:
            chunk_duration = time.time() - chunk_start
            log_step("GEMINI_TEXT_REFINE_ERROR", file_id, f"Error refining chunk {chunk_idx//CHUNK_SIZE + 1}: {str(e)}", chunk_duration, {"error_type": type(e).__name__})
            traceback.print_exc()
            # Fallback: use original segments
            refined_segments.extend(chunk)

    log_step("GEMINI_TEXT_REFINE", file_id, f"Text refinement completed. Total segments: {len(refined_segments)}")
    return refined_segments

def assign_speakers_by_content(raw_segments, file_id: int = 0):
    """
    Assign Mod/Resp labels to segments based on content analysis using Gemini.
    Since whisper-1 doesn't have built-in diarization, we analyze each segment's content
    to determine if it's from Mod (interviewer) or Resp (respondent).
    Optimized for ACCURACY: Analyzes segments in context to maintain conversation flow.
    """
    log_step("GEMINI_SPEAKER_ASSIGN", file_id, "Assigning speakers (Mod/Resp) based on content analysis (Model: gemini-2.5-flash)")
    
    # Initialize Client
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Process segments in batches to maintain context and conversation flow
    # Larger batches = better context understanding
    BATCH_SIZE = 15  # Process 15 segments at a time for good context
    processed_segments = []
    
    for batch_idx in range(0, len(raw_segments), BATCH_SIZE):
        batch = raw_segments[batch_idx:batch_idx + BATCH_SIZE]
        batch_start = time.time()
        
        # Prepare segments with index for reference
        segments_with_index = [
            {
                "index": batch_idx + i,
                "text": seg.get('text', ''),
                "start": seg.get('start', 0),
                "end": seg.get('end', 0)
            }
            for i, seg in enumerate(batch)
        ]
        
        segments_json = json.dumps(segments_with_index, ensure_ascii=False, indent=2)
        
        # Get previous batch context for better continuity
        prev_context = ""
        if batch_idx > 0:
            prev_batch = raw_segments[max(0, batch_idx - BATCH_SIZE):batch_idx]
            prev_texts = [seg.get('text', '') for seg in prev_batch[-5:]]  # Last 5 segments
            prev_context = " ".join(prev_texts)
        
        # MASTER PROMPT: Context-aware diarization with flow analysis
        DIARIZATION_FIX_PROMPT = f"""Bạn là Chuyên gia Ngôn ngữ học Tiếng Việt chuyên về phân tích hội thoại Phỏng vấn sâu (In-depth Interview).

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
  {{"index": 0, "speaker": "Resp", "text": "Có điểm gì hả anh?"}},  <-- SAI, đây là câu hỏi
  {{"index": 1, "speaker": "Mod", "text": "Nhân viên bên này biết đổi người..."}}, <-- SAI, đây là nhận xét
  {{"index": 2, "speaker": "Resp", "text": "Còn gì nữa không ạ?"}}, <-- SAI, đây là câu hỏi
  {{"index": 3, "speaker": "Mod", "text": "Không."}} <-- SAI, đây là câu trả lời
]

Output Đúng (Bạn phải trả về thế này):
[
  {{"index": 0, "speaker": "Mod", "text": "Có điểm gì hả anh?"}},
  {{"index": 1, "speaker": "Resp", "text": "Nhân viên bên này biết đổi người, nói chuyện với người khác."}},
  {{"index": 2, "speaker": "Mod", "text": "Còn gì nữa không ạ?"}},
  {{"index": 3, "speaker": "Resp", "text": "Không."}}
]

NGỮ CẢNH TRƯỚC ĐÓ (để hiểu luồng hội thoại):
{prev_context if prev_context else "(Không có ngữ cảnh trước)"}

CÁC ĐOẠN CẦN PHÂN TÍCH VÀ SỬA:
{segments_json}

YÊU CẦU OUTPUT:
- Chỉ trả về JSON Array đã sửa lại vai (speaker) chính xác
- Giữ nguyên index và text
- Format: [{{"index": 0, "speaker": "Mod"}}, {{"index": 1, "speaker": "Resp"}}, ...]
- Phân tích KỸ LƯỠNG dựa trên LUẬT 1 và LUẬT 2
- Sửa TẤT CẢ các lỗi gán sai vai

OUTPUT STRICT JSON ONLY. NO MARKDOWN."""
        
        prompt = DIARIZATION_FIX_PROMPT

        try:
            api_start = time.time()
            # Add delay between batches to respect rate limits
            if batch_idx > 0:
                time.sleep(10)  # Wait 10 seconds between batches
            
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            api_duration = time.time() - api_start
            log_step("GEMINI_SPEAKER_ASSIGN_API", file_id, f"Speaker assignment API call completed (batch {batch_idx//BATCH_SIZE + 1})", api_duration)
            
            text_resp = response.text.strip()
            
            # Clean markdown
            if text_resp.startswith("```json"):
                text_resp = text_resp[7:]
            elif text_resp.startswith("```"):
                text_resp = text_resp[3:]
            if text_resp.endswith("```"):
                text_resp = text_resp[:-3]
            
            assignments = json.loads(text_resp.strip())
            
            # Create mapping from index to speaker
            index_to_speaker = {item.get('index'): item.get('speaker', 'Mod') for item in assignments}
            
            # Apply assignments to segments with validation
            for i, seg in enumerate(batch):
                segment_index = batch_idx + i
                text = seg.get('text', '').strip()
                assigned_speaker = index_to_speaker.get(segment_index, 'Mod' if i == 0 else 'Resp')
                
                # VALIDATION: Fix obvious mistakes based on content
                # Rule 1: If text ends with "?" or contains question words, it's likely Mod
                is_question = text.endswith('?') or text.endswith('ạ?') or any(q in text for q in [
                    'Còn gì nữa không', 'Có điểm gì', 'Điều gì', 'Tại sao', 'Làm thế nào',
                    'Bạn có thể', 'Anh có thể', 'Chị có thể', 'Còn gì', 'Gì nữa'
                ])
                
                # Rule 2: If text is very short answer (1-2 words) and previous was question, it's likely Resp
                is_short_answer = len(text.split()) <= 3 and text in ['Không.', 'Có.', 'Vâng.', 'Ừ.', 'Đúng.', 'Không', 'Có', 'Vâng', 'Ừ', 'Đúng']
                
                # Rule 3: If text contains "em" and is not a question, it's likely Resp
                has_em = 'em' in text.lower() and not is_question
                
                # Rule 4: If text contains "anh/chị" and is a question, it's likely Mod
                has_anh_chi = any(term in text for term in ['anh', 'chị', 'bạn']) and is_question
                
                # Apply validation rules (override Gemini's assignment if clearly wrong)
                if is_question and assigned_speaker == 'Resp':
                    # Question should be Mod
                    assigned_speaker = 'Mod'
                    log_step("GEMINI_SPEAKER_VALIDATION", file_id, f"Fixed: Question '{text[:50]}...' was Resp, changed to Mod")
                elif is_short_answer and assigned_speaker == 'Mod':
                    # Short answer should be Resp
                    assigned_speaker = 'Resp'
                    log_step("GEMINI_SPEAKER_VALIDATION", file_id, f"Fixed: Short answer '{text}' was Mod, changed to Resp")
                elif has_em and assigned_speaker == 'Mod' and not is_question:
                    # "em" in non-question should be Resp
                    assigned_speaker = 'Resp'
                    log_step("GEMINI_SPEAKER_VALIDATION", file_id, f"Fixed: Text with 'em' '{text[:50]}...' was Mod, changed to Resp")
                elif has_anh_chi and assigned_speaker == 'Resp':
                    # Question with "anh/chị" should be Mod
                    assigned_speaker = 'Mod'
                    log_step("GEMINI_SPEAKER_VALIDATION", file_id, f"Fixed: Question with 'anh/chị' '{text[:50]}...' was Resp, changed to Mod")
                
                processed_segments.append({
                    "text": seg.get('text', ''),
                    "start": seg.get('start', 0),
                    "end": seg.get('end', 0),
                    "speaker": assigned_speaker
                })
            
            batch_duration = time.time() - batch_start
            log_step("GEMINI_SPEAKER_ASSIGN_BATCH", file_id, f"Batch {batch_idx//BATCH_SIZE + 1} completed", batch_duration, {
                "segments_processed": len(batch)
            })
            
        except Exception as e:
            batch_duration = time.time() - batch_start
            log_step("GEMINI_SPEAKER_ASSIGN_ERROR", file_id, f"Error assigning speakers for batch {batch_idx//BATCH_SIZE + 1}: {str(e)}", batch_duration, {"error_type": type(e).__name__})
            traceback.print_exc()
            # Fallback: Alternate between Mod and Resp
            for i, seg in enumerate(batch):
                processed_segments.append({
                    "text": seg.get('text', ''),
                    "start": seg.get('start', 0),
                    "end": seg.get('end', 0),
                    "speaker": 'Mod' if i % 2 == 0 else 'Resp'  # Alternate fallback
                })
    
    log_step("GEMINI_SPEAKER_ASSIGN", file_id, f"Speaker assignment completed. Total segments: {len(processed_segments)}")
    return processed_segments

def extract_insights_gemini(full_text, file_id: int = 0):
    """
    Extracts summary, key insights, and sentiment using Gemini (New SDK).
    """
    log_step("GEMINI_INSIGHTS", file_id, f"Extracting Insights (Model: gemini-2.5-flash) | Text length: {len(full_text)}")
    client = genai.Client(api_key=GEMINI_API_KEY)
    insights_start = time.time()
    
    # Use more text for better insights (increased from 20000 to 30000 chars for accuracy)
    # Only truncate if extremely long to avoid API limits
    text_to_analyze = full_text[:30000] if len(full_text) > 30000 else full_text
    
    prompt = f"""Bạn là AI chuyên phân tích hội thoại nghiên cứu thị trường.

Hãy đọc đoạn hội thoại phỏng vấn sau và tóm tắt một cách đơn giản, ngắn gọn bằng tiếng Việt.

HỘI THOẠI:
{text_to_analyze}

YÊU CẦU:
1. Tóm tắt nội dung cuộc phỏng vấn một cách đơn giản, dễ hiểu (khoảng 3-5 câu)
2. Liệt kê các điểm chính được đề cập (2-4 điểm)
3. Đánh giá cảm xúc/tone của cuộc phỏng vấn (Tích cực/Trung tính/Tiêu cực)

LƯU Ý:
- Tất cả nội dung trả về PHẢI bằng tiếng Việt
- Tóm tắt ngắn gọn, không cần quá chi tiết
- Chỉ nêu những điểm quan trọng nhất

ĐỊNH DẠNG ĐẦU RA (JSON nghiêm ngặt):
{{
    "summary": "Tóm tắt ngắn gọn cuộc phỏng vấn bằng tiếng Việt (3-5 câu)",
    "key_insights": ["Điểm chính 1", "Điểm chính 2", "Điểm chính 3"],
    "sentiment": "Tích cực/Trung tính/Tiêu cực - Lý do ngắn gọn"
}}

CHỈ TRẢ VỀ JSON, KHÔNG CÓ MARKDOWN, KHÔNG CÓ GIẢI THÍCH THÊM."""
    
    try:
        api_start = time.time()
        # Add delay before insights call to respect rate limits (5 RPM)
        time.sleep(12)  # Wait 12 seconds (5 RPM = 1 request per 12 seconds)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        api_duration = time.time() - api_start
        log_step("GEMINI_INSIGHTS_API", file_id, "Insights API call completed", api_duration)
        
        text_resp = response.text.strip()
        
        # Log raw response for debugging
        log_step("GEMINI_INSIGHTS_RAW", file_id, f"Raw response preview: {text_resp[:200]}...")
        
        # Clean markdown formatting
        if text_resp.startswith("```json"):
            text_resp = text_resp[7:]
        elif text_resp.startswith("```"):
            text_resp = text_resp[3:]
        if text_resp.endswith("```"):
            text_resp = text_resp[:-3]
            
        text_resp = text_resp.strip()
        
        # Try to parse JSON
        try:
            result = json.loads(text_resp)
        except json.JSONDecodeError as json_err:
            log_step("GEMINI_INSIGHTS_JSON_ERROR", file_id, f"JSON parse error: {str(json_err)} | Response: {text_resp[:500]}")
            # Try to extract JSON from response if it's embedded in text
            import re
            json_match = re.search(r'\{[^{}]*"summary"[^{}]*\}', text_resp, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                raise json_err
        
        # Validate result structure
        if not isinstance(result, dict):
            raise ValueError(f"Expected dict, got {type(result)}")
        
        # Ensure all required fields exist
        if "summary" not in result:
            result["summary"] = ""
        if "key_insights" not in result:
            result["key_insights"] = []
        if "sentiment" not in result:
            result["sentiment"] = ""
        
        # Ensure key_insights is a list
        if isinstance(result["key_insights"], str):
            # Try to parse if it's a string representation of a list
            try:
                result["key_insights"] = json.loads(result["key_insights"])
            except:
                result["key_insights"] = [result["key_insights"]]
        
        insights_duration = time.time() - insights_start
        log_step("GEMINI_INSIGHTS", file_id, "Insights extraction completed", insights_duration, {
            "has_summary": bool(result.get("summary")),
            "has_insights": bool(result.get("key_insights")),
            "insights_count": len(result.get("key_insights", [])),
            "has_sentiment": bool(result.get("sentiment"))
        })
        return result
        
    except Exception as e:
        insights_duration = time.time() - insights_start
        log_step("GEMINI_INSIGHTS_ERROR", file_id, f"Insight extraction error: {str(e)}", insights_duration, {"error_type": type(e).__name__})
        traceback.print_exc()
        return {
            "summary": "Could not generate summary.",
            "key_insights": ["Error processing insights"],
            "sentiment": "Unknown"
        }

@celery_app.task(bind=True)
def process_file_pipeline(self, file_id: int):
    """Main processing pipeline with detailed logging"""
    pipeline_start = time.time()
    log_step("PIPELINE_START", file_id, "=" * 60)
    log_step("PIPELINE_START", file_id, "Starting file processing pipeline")
    
    db: Session = SessionLocal()
    try:
        file_record = db.query(InterviewFile).filter(InterviewFile.id == file_id).first()
        if not file_record:
            log_step("PIPELINE_ERROR", file_id, "File not found in database")
            return "File not found"
        
        input_path = file_record.file_path
        
        # Log file information
        if os.path.exists(input_path):
            file_size = os.path.getsize(input_path)
            log_step("FILE_INFO", file_id, f"File: {file_record.filename}", extra={
                "file_size": file_size,
                "file_size_human": format_size(file_size),
                "file_path": input_path
            })
        else:
            log_step("PIPELINE_ERROR", file_id, f"File not found at path: {input_path}")
            update_file_status(file_id, "failed", f"File not found: {input_path}")
            return
        
        update_file_status(file_id, "processing_audio")
        
        # 1. Extract Audio
        audio_path = input_path + ".converted.mp3"
        log_step("STEP_1_AUDIO", file_id, "Starting audio extraction with FFmpeg")
        audio_start = time.time()
        try:
            (
                ffmpeg
                .input(input_path)
                .output(audio_path, ac=1, ar='16000')
                .overwrite_output()
                .run(quiet=True)
            )
            audio_duration = time.time() - audio_start
            if os.path.exists(audio_path):
                audio_size = os.path.getsize(audio_path)
                log_step("STEP_1_AUDIO", file_id, "Audio extraction completed", audio_duration, {
                    "audio_size": audio_size,
                    "audio_size_human": format_size(audio_size),
                    "compression_ratio": f"{(1 - audio_size/file_size)*100:.1f}%" if file_size > 0 else "N/A"
                })
            else:
                log_step("STEP_1_AUDIO", file_id, "Audio file created but not found", audio_duration)
        except ffmpeg.Error as e:
            audio_duration = time.time() - audio_start
            err = e.stderr.decode() if e.stderr else str(e)
            log_step("STEP_1_AUDIO_ERROR", file_id, f"FFmpeg error: {err}", audio_duration, {"error_type": "FFmpegError"})
            update_file_status(file_id, "failed", f"FFmpeg error: {err}")
            return
        
        # 2. Transcribe with Whisper-1 (Best accuracy for Vietnamese)
        update_file_status(file_id, "transcribing")
        log_step("STEP_2_TRANSCRIBE", file_id, "Starting transcription with Whisper-1 (best accuracy model)")
        whisper_start = time.time()
        
        try:
        with open(audio_path, "rb") as audio_file:
                api_start = time.time()
                # Use whisper-1 for best transcription accuracy
            transcript_response = openai.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file,
                    response_format="verbose_json",
                    language="vi",
                    prompt="Đây là một cuộc phỏng vấn nghiên cứu thị trường bằng tiếng Việt. Người phỏng vấn hỏi và người được phỏng vấn trả lời."
                )
                api_duration = time.time() - api_start
                log_step("STEP_2_TRANSCRIBE_API", file_id, "Whisper-1 API call completed", api_duration, {
                    "audio_size": os.path.getsize(audio_path) if os.path.exists(audio_path) else 0,
                    "model": "whisper-1",
                    "language": transcript_response.language if hasattr(transcript_response, 'language') else "vi"
                })
            
            # Extract segments from verbose_json response
            raw_segments_objects = transcript_response.segments if hasattr(transcript_response, 'segments') and transcript_response.segments else []
            
            # Convert to dicts (no speaker labels yet - will be assigned by Pyannote)
            whisper_segments = []
            if raw_segments_objects:
                for s in raw_segments_objects:
                    whisper_segments.append({
                "text": s.text,
                "start": s.start,
                "end": s.end
                    })
            else:
                # Fallback: if no segments, create one from full text
                if hasattr(transcript_response, 'text') and transcript_response.text:
                    whisper_segments = [{
                        "text": transcript_response.text,
                        "start": 0.0,
                        "end": transcript_response.duration if hasattr(transcript_response, 'duration') else 0.0
                    }]
            
            whisper_duration = time.time() - whisper_start
            total_duration = sum([s.get('end', 0) - s.get('start', 0) for s in whisper_segments])
            log_step("STEP_2_TRANSCRIBE", file_id, "Whisper-1 transcription completed", whisper_duration, {
                "segments_count": len(whisper_segments),
                "total_audio_duration": f"{total_duration:.2f}s",
                "transcription_speed": f"{total_duration/whisper_duration:.2f}x" if whisper_duration > 0 else "N/A",
                "full_text_length": len(transcript_response.text) if hasattr(transcript_response, 'text') else 0
            })
        except Exception as e:
            whisper_duration = time.time() - whisper_start
            log_step("STEP_2_TRANSCRIBE_ERROR", file_id, f"Transcription error: {str(e)}", whisper_duration, {"error_type": type(e).__name__})
            traceback.print_exc()
            update_file_status(file_id, "failed", f"Transcription error: {str(e)}")
            return
        
        # 3. Acoustic Diarization with Pyannote.audio
        update_file_status(file_id, "diarizing")
        log_step("STEP_3_DIARIZE", file_id, "Starting acoustic diarization with Pyannote.audio")
        diarize_start = time.time()
        try:
            from services.diarization import diarize_audio, merge_whisper_with_diarization, map_speaker_roles_with_gemini
            
            # Step 3.1: Perform acoustic diarization
            diarization_segments = diarize_audio(audio_path, file_id)
            log_step("STEP_3_1_PYANNOTE", file_id, "Pyannote diarization completed", extra={
                "diarization_segments": len(diarization_segments),
                "unique_speakers": len(set([s.get("speaker") for s in diarization_segments]))
            })
            
            # Step 3.2: Merge Whisper segments with Pyannote diarization
            merged_segments = merge_whisper_with_diarization(whisper_segments, diarization_segments, file_id)
            log_step("STEP_3_2_MERGE", file_id, "Merge Whisper with Pyannote completed", extra={
                "merged_segments": len(merged_segments)
            })
            
            # Step 3.3: Map speaker roles (SPEAKER_00/01 -> Mod/Resp) with Gemini
            segments_with_speakers = map_speaker_roles_with_gemini(merged_segments, file_id)
            
            diarize_duration = time.time() - diarize_start
            unique_speakers = set([s.get('speaker') for s in segments_with_speakers])
            log_step("STEP_3_DIARIZE", file_id, "Acoustic diarization completed", diarize_duration, {
                "input_segments": len(whisper_segments),
                "diarization_segments": len(diarization_segments),
                "output_segments": len(segments_with_speakers) if segments_with_speakers else 0,
                "unique_speakers": len(unique_speakers),
                "speakers": list(unique_speakers)
            })
        except Exception as e:
            diarize_duration = time.time() - diarize_start
            log_step("STEP_3_DIARIZE_ERROR", file_id, f"Error in acoustic diarization: {str(e)}", diarize_duration, {"error_type": type(e).__name__})
            traceback.print_exc()
            # Fallback: Use content-based assignment
            log_step("STEP_3_DIARIZE_FALLBACK", file_id, "Falling back to content-based speaker assignment")
            try:
                segments_with_speakers = assign_speakers_by_content(whisper_segments, file_id)
            except:
                # Final fallback: Alternate between Mod and Resp
                segments_with_speakers = []
                for i, seg in enumerate(whisper_segments):
                    segments_with_speakers.append({
                        "text": seg.get('text', ''),
                        "start": seg.get('start', 0),
                        "end": seg.get('end', 0),
                        "speaker": 'Mod' if i % 2 == 0 else 'Resp'
                    })
                log_step("STEP_3_DIARIZE_FALLBACK", file_id, "Using fallback speaker assignment (alternating)")

        if not segments_with_speakers:
            log_step("STEP_3_DIARIZE_WARNING", file_id, "No segments returned from mapping. Using raw segments.")
            segments_with_speakers = raw_segments
        
        # 3.5. Refine text with Gemini - ONLY fix spelling/typos, NO content changes
        update_file_status(file_id, "refining_text")
        log_step("STEP_3_5_REFINE", file_id, "Refining text - fixing spelling/typos only")
        refine_start = time.time()
        try:
            processed_segments = refine_text_accuracy_only(segments_with_speakers, file_id)
            refine_duration = time.time() - refine_start
            log_step("STEP_3_5_REFINE", file_id, "Text refinement completed", refine_duration, {
                "input_segments": len(segments_with_speakers),
                "output_segments": len(processed_segments) if processed_segments else 0
            })
        except Exception as e:
            refine_duration = time.time() - refine_start
            log_step("STEP_3_5_REFINE_ERROR", file_id, f"Error in text refinement: {str(e)}", refine_duration, {"error_type": type(e).__name__})
            traceback.print_exc()
            # Fallback: Use segments as-is
            processed_segments = segments_with_speakers
            log_step("STEP_3_5_REFINE_FALLBACK", file_id, "Using original text without refinement")

        # 4. Extract Insights (OPTIONAL - can be skipped to save API calls)
        # Insights are secondary, transcript is primary
        ENABLE_INSIGHTS = os.getenv("ENABLE_INSIGHTS", "true").lower() == "true"
        
        if ENABLE_INSIGHTS:
            update_file_status(file_id, "analyzing_insights")
            log_step("STEP_4_INSIGHTS", file_id, "Starting insights extraction (optional)")
            insights_start = time.time()
            full_text = " ".join([f"{s.get('speaker', 'Unknown')}: {s.get('text', '')}" for s in processed_segments])
            log_step("STEP_4_INSIGHTS", file_id, f"Full text length: {len(full_text)} characters")
            
            try:
                # Add delay before insights call to respect rate limits
                time.sleep(12)  # Wait 12 seconds (5 RPM = 1 request per 12 seconds)
                insights_data = extract_insights_gemini(full_text, file_id)
                insights_duration = time.time() - insights_start
                log_step("STEP_4_INSIGHTS", file_id, "Insights extraction completed", insights_duration)
            except Exception as e:
                insights_duration = time.time() - insights_start
                log_step("STEP_4_INSIGHTS_ERROR", file_id, f"Insights extraction failed (non-critical): {str(e)}", insights_duration, {"error_type": type(e).__name__})
                # Insights are optional, continue with empty insights
                insights_data = {
                    "summary": "",
                    "key_insights": [],
                    "sentiment": ""
                }
        else:
            log_step("STEP_4_INSIGHTS", file_id, "Insights extraction skipped (ENABLE_INSIGHTS=false)")
            insights_data = {
                "summary": "",
                "key_insights": [],
                "sentiment": ""
            }
        
        # 5. Save to Database
        log_step("STEP_5_DATABASE", file_id, "Saving results to database")
        db_start = time.time()
        file_record.summary = insights_data.get("summary", "")
        file_record.key_insights = str(insights_data.get("key_insights", []))
        file_record.sentiment_analysis = insights_data.get("sentiment", "")
        
        db.query(TranscriptSegment).filter(TranscriptSegment.file_id == file_id).delete()
        
        segments_saved = 0
        for seg in processed_segments:
            new_seg = TranscriptSegment(
                file_id=file_id,
                speaker_label=seg.get('speaker', 'Unknown'),
                start_time=seg.get('start', 0.0),
                end_time=seg.get('end', 0.0),
                text_content=seg.get('text', ''),
                is_edited=False
            )
            db.add(new_seg)
            segments_saved += 1
        
        db.commit()
        db_duration = time.time() - db_start
        log_step("STEP_5_DATABASE", file_id, "Database save completed", db_duration, {"segments_saved": segments_saved})
        
        update_file_status(file_id, "done")
        
        # Cleanup
        if os.path.exists(audio_path):
            cleanup_size = os.path.getsize(audio_path)
            os.remove(audio_path)
            log_step("CLEANUP", file_id, f"Removed temporary audio file", extra={"cleaned_size": format_size(cleanup_size)})
        
        pipeline_duration = time.time() - pipeline_start
        log_step("PIPELINE_SUCCESS", file_id, "Pipeline completed successfully", pipeline_duration, {
            "total_steps": 5,
            "file_size": format_size(file_size),
            "segments_count": segments_saved
        })
        log_step("PIPELINE_SUCCESS", file_id, "=" * 60)

    except Exception as e:
        pipeline_duration = time.time() - pipeline_start
        trace = traceback.format_exc()
        log_step("PIPELINE_FAILED", file_id, f"Pipeline failed: {str(e)}", pipeline_duration, {
            "error_type": type(e).__name__,
            "traceback": trace
        })
        print(f"Pipeline Failed: {trace}")
        update_file_status(file_id, "failed", f"Pipeline failed: {str(e)}")
    finally:
        db.close()
