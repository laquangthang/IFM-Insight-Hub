"""
Acoustic Diarization Service using Pyannote.audio
This service performs true speaker identification based on audio waveform analysis.
"""

import os
import time
from typing import List, Dict, Tuple
from pyannote.audio import Pipeline
import torch

# HuggingFace token for accessing Pyannote models
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")

if not HUGGINGFACE_TOKEN:
    raise ValueError("HUGGINGFACE_TOKEN not found in environment variables. Please add it to .env file.")


def load_diarization_pipeline():
    """
    Load Pyannote speaker diarization pipeline.
    This is a singleton to avoid reloading the model multiple times.
    """
    if not hasattr(load_diarization_pipeline, 'pipeline'):
        print("Loading Pyannote speaker diarization pipeline...")
        load_diarization_pipeline.pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-3.1",
            use_auth_token=HUGGINGFACE_TOKEN
        )
        # Move to GPU if available
        if torch.cuda.is_available():
            load_diarization_pipeline.pipeline = load_diarization_pipeline.pipeline.to(torch.device("cuda"))
            print("Pyannote pipeline loaded on GPU")
        else:
            print("Pyannote pipeline loaded on CPU")
    return load_diarization_pipeline.pipeline


def diarize_audio(audio_path: str, file_id: int = 0) -> List[Dict]:
    """
    Perform acoustic diarization on audio file using Pyannote.
    
    Args:
        audio_path: Path to the audio file (should be .wav or .mp3)
        file_id: File ID for logging purposes
    
    Returns:
        List of diarization segments with format:
        [
            {"start": 0.0, "end": 5.2, "speaker": "SPEAKER_00"},
            {"start": 5.2, "end": 10.5, "speaker": "SPEAKER_01"},
            ...
        ]
    """
    print(f"[File {file_id}] Starting acoustic diarization with Pyannote...")
    diarize_start = time.time()
    
    try:
        # Load pipeline
        pipeline = load_diarization_pipeline()
        
        # Run diarization
        # Pyannote accepts various audio formats, but works best with .wav
        # The converted .mp3 from FFmpeg should work fine
        print(f"[File {file_id}] Processing audio file: {audio_path}")
        diarization = pipeline({"audio": audio_path})
        
        # Convert to list of dictionaries
        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append({
                "start": float(turn.start),
                "end": float(turn.end),
                "speaker": speaker  # e.g., "SPEAKER_00", "SPEAKER_01"
            })
        
        diarize_duration = time.time() - diarize_start
        unique_speakers = set([s["speaker"] for s in segments])
        print(f"[File {file_id}] Acoustic diarization completed in {diarize_duration:.2f}s")
        print(f"[File {file_id}] Found {len(segments)} segments with {len(unique_speakers)} speakers: {sorted(unique_speakers)}")
        
        return segments
        
    except Exception as e:
        diarize_duration = time.time() - diarize_start
        print(f"[File {file_id}] ERROR in acoustic diarization: {str(e)}")
        import traceback
        traceback.print_exc()
        raise


def merge_whisper_with_diarization(
    whisper_segments: List[Dict],
    diarization_segments: List[Dict],
    file_id: int = 0
) -> List[Dict]:
    """
    Merge Whisper text segments with Pyannote diarization segments based on timestamp intersection.
    
    Args:
        whisper_segments: List of Whisper segments with format:
            [{"text": "...", "start": 0.0, "end": 5.2}, ...]
        diarization_segments: List of Pyannote segments with format:
            [{"start": 0.0, "end": 5.2, "speaker": "SPEAKER_00"}, ...]
        file_id: File ID for logging
    
    Returns:
        List of merged segments with format:
        [
            {"text": "...", "start": 0.0, "end": 5.2, "speaker": "SPEAKER_00"},
            ...
        ]
    """
    print(f"[File {file_id}] Merging Whisper segments with Pyannote diarization...")
    merge_start = time.time()
    
    merged_segments = []
    
    for whisper_seg in whisper_segments:
        whisper_start = whisper_seg.get("start", 0.0)
        whisper_end = whisper_seg.get("end", 0.0)
        whisper_text = whisper_seg.get("text", "")
        
        # Find the diarization segment that has the most overlap with this whisper segment
        # We use the center point of the whisper segment to determine the speaker
        whisper_center = (whisper_start + whisper_end) / 2.0
        
        # Find the diarization segment that contains the center point
        assigned_speaker = None
        max_overlap = 0
        
        for diar_seg in diarization_segments:
            diar_start = diar_seg.get("start", 0.0)
            diar_end = diar_seg.get("end", 0.0)
            
            # Check if center point is within this diarization segment
            if diar_start <= whisper_center <= diar_end:
                assigned_speaker = diar_seg.get("speaker", "SPEAKER_00")
                break
            
            # Calculate overlap as fallback
            overlap_start = max(whisper_start, diar_start)
            overlap_end = min(whisper_end, diar_end)
            if overlap_start < overlap_end:
                overlap_duration = overlap_end - overlap_start
                if overlap_duration > max_overlap:
                    max_overlap = overlap_duration
                    assigned_speaker = diar_seg.get("speaker", "SPEAKER_00")
        
        # Default to SPEAKER_00 if no match found
        if assigned_speaker is None:
            assigned_speaker = "SPEAKER_00"
            print(f"[File {file_id}] WARNING: No diarization match for segment at {whisper_start:.2f}-{whisper_end:.2f}s, defaulting to SPEAKER_00")
        
        merged_segments.append({
            "text": whisper_text,
            "start": whisper_start,
            "end": whisper_end,
            "speaker": assigned_speaker
        })
    
    merge_duration = time.time() - merge_start
    print(f"[File {file_id}] Merge completed in {merge_duration:.2f}s: {len(merged_segments)} segments")
    
    return merged_segments


def map_speaker_roles_with_gemini(
    merged_segments: List[Dict],
    file_id: int = 0
) -> List[Dict]:
    """
    Map Pyannote speaker labels (SPEAKER_00, SPEAKER_01) to Mod/Resp using Gemini.
    Analyzes the first few segments to identify which speaker is the interviewer.
    
    Args:
        merged_segments: List of segments with Pyannote speaker labels
        file_id: File ID for logging
    
    Returns:
        List of segments with Mod/Resp labels
    """
    from google import genai
    import json
    
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not found in environment variables")
    
    print(f"[File {file_id}] Mapping speaker roles (SPEAKER_XX -> Mod/Resp) with Gemini...")
    map_start = time.time()
    
    # Get unique speakers
    unique_speakers = sorted(set([seg.get("speaker") for seg in merged_segments]))
    
    if len(unique_speakers) == 0:
        print(f"[File {file_id}] WARNING: No speakers found, defaulting all to Mod")
        return [{"speaker": "Mod", **{k: v for k, v in seg.items() if k != "speaker"}} for seg in merged_segments]
    
    if len(unique_speakers) == 1:
        # Only one speaker, assume it's Mod
        print(f"[File {file_id}] Only one speaker found, defaulting to Mod")
        return [{"speaker": "Mod", **{k: v for k, v in seg.items() if k != "speaker"}} for seg in merged_segments]
    
    # Get first 5 segments for each speaker to analyze
    speaker_samples = {}
    for speaker in unique_speakers:
        speaker_segments = [seg for seg in merged_segments if seg.get("speaker") == speaker]
        # Take first 5 segments or all if less than 5
        samples = speaker_segments[:5]
        speaker_texts = [seg.get("text", "") for seg in samples]
        speaker_samples[speaker] = " ".join(speaker_texts)
    
    # Prepare prompt for Gemini
    samples_json = json.dumps(speaker_samples, ensure_ascii=False, indent=2)
    
    prompt = f"""Bạn là AI chuyên phân tích hội thoại phỏng vấn nghiên cứu thị trường tiếng Việt.

NHIỆM VỤ:
Phân tích nội dung của các người nói và xác định ai là "Mod" (Phỏng vấn viên) và ai là "Resp" (Đáp viên).

QUY TẮC NHẬN DIỆN:
1. **MOD (Phỏng vấn viên)**: 
   - Người đặt câu hỏi: "Điều gì...", "Tại sao...", "Còn gì nữa không?", "Anh/chị có thể..."
   - Câu kết thúc bằng dấu hỏi (?)
   - Gọi đối phương là "anh/chị", "anh", "chị" (KHÔNG xưng "em")
   - Thường nói ngắn gọn, câu hỏi nhiều hơn

2. **RESP (Đáp viên)**:
   - Người trả lời câu hỏi, đưa ra nhận xét, kể chuyện
   - Xưng "em", "mình", "tôi" và gọi đối phương là "anh/chị"
   - Nói dài hơn, giải thích chi tiết, mô tả trải nghiệm
   - Câu trả lời về trải nghiệm: "Nhân viên bên này...", "Em thấy..."

NỘI DUNG MẪU CỦA CÁC NGƯỜI NÓI (5 đoạn đầu tiên):
{samples_json}

YÊU CẦU:
- Phân tích kỹ nội dung của từng speaker
- Xác định rõ ai là Mod, ai là Resp
- Trả về JSON mapping từ speaker label sang Mod/Resp
- Ví dụ: {{"SPEAKER_00": "Mod", "SPEAKER_01": "Resp"}}

OUTPUT STRICT JSON ONLY. NO MARKDOWN."""

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        
        text_resp = response.text.strip()
        
        # Clean markdown
        if text_resp.startswith("```json"):
            text_resp = text_resp[7:]
        elif text_resp.startswith("```"):
            text_resp = text_resp[3:]
        if text_resp.endswith("```"):
            text_resp = text_resp[:-3]
        
        speaker_mapping = json.loads(text_resp.strip())
        print(f"[File {file_id}] Speaker mapping from Gemini: {speaker_mapping}")
        
        # Apply mapping to all segments
        mapped_segments = []
        for seg in merged_segments:
            original_speaker = seg.get("speaker", "SPEAKER_00")
            mapped_speaker = speaker_mapping.get(original_speaker, "Mod" if original_speaker == unique_speakers[0] else "Resp")
            
            mapped_segments.append({
                "text": seg.get("text", ""),
                "start": seg.get("start", 0.0),
                "end": seg.get("end", 0.0),
                "speaker": mapped_speaker
            })
        
        map_duration = time.time() - map_start
        print(f"[File {file_id}] Role mapping completed in {map_duration:.2f}s")
        
        return mapped_segments
        
    except Exception as e:
        map_duration = time.time() - map_start
        print(f"[File {file_id}] ERROR in role mapping: {str(e)}")
        # Fallback: First speaker is Mod, others are Resp
        print(f"[File {file_id}] Using fallback: {unique_speakers[0]} -> Mod, others -> Resp")
        mapped_segments = []
        for seg in merged_segments:
            original_speaker = seg.get("speaker", "SPEAKER_00")
            mapped_speaker = "Mod" if original_speaker == unique_speakers[0] else "Resp"
            mapped_segments.append({
                "text": seg.get("text", ""),
                "start": seg.get("start", 0.0),
                "end": seg.get("end", 0.0),
                "speaker": mapped_speaker
            })
        return mapped_segments

