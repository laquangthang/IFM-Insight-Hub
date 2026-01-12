# Hướng dẫn Logging và Debug

## Tính năng Logging mới

Hệ thống đã được nâng cấp với logging chi tiết để theo dõi:
- ✅ Dung lượng file upload
- ✅ Tốc độ upload
- ✅ Thời gian từng bước xử lý
- ✅ Tốc độ xử lý từng quy trình
- ✅ Chi tiết lỗi nếu có

## Các bước được log

### 1. Upload File
```
[UPLOAD] Starting upload: filename.mp3 (Project: 1)
[UPLOAD] Upload completed: filename.mp3
[UPLOAD] File size: 2.45 MB | Duration: 1.23s | Speed: 1.99 MB/s
```

### 2. Processing Pipeline

#### Step 1: Audio Extraction
```
[File 1] [STEP_1_AUDIO] Starting audio extraction with FFmpeg
[File 1] [STEP_1_AUDIO] Audio extraction completed (Duration: 5.23s)
  | Extra: {"audio_size": 1234567, "audio_size_human": "1.18 MB", "compression_ratio": "51.8%"}
```

#### Step 2: Transcription (Whisper)
```
[File 1] [STEP_2_TRANSCRIBE] Starting Whisper transcription
[File 1] [STEP_2_TRANSCRIBE_API] Whisper API call completed (Duration: 12.45s)
[File 1] [STEP_2_TRANSCRIBE] Whisper transcription completed (Duration: 13.21s)
  | Extra: {"segments_count": 45, "total_audio_duration": "180.50s", "transcription_speed": "13.66x"}
```

#### Step 3: Diarization (Gemini)
```
[File 1] [STEP_3_DIARIZE] Starting Gemini diarization
[File 1] [GEMINI_DIARIZATION] Processing 1 chunk(s)
[File 1] [GEMINI_CHUNK] Processing chunk 1/1 (segments: 45)
[File 1] [GEMINI_API] API call completed (Duration: 8.32s)
[File 1] [GEMINI_CHUNK] Chunk 1 completed (Duration: 8.45s)
[File 1] [STEP_3_DIARIZE] Gemini diarization completed (Duration: 8.67s)
  | Extra: {"input_segments": 45, "output_segments": 45}
```

#### Step 4: Insights Extraction
```
[File 1] [STEP_4_INSIGHTS] Starting insights extraction
[File 1] [STEP_4_INSIGHTS] Full text length: 12345 characters
[File 1] [GEMINI_INSIGHTS_API] Insights API call completed (Duration: 5.12s)
[File 1] [STEP_4_INSIGHTS] Insights extraction completed (Duration: 5.34s)
```

#### Step 5: Database Save
```
[File 1] [STEP_5_DATABASE] Saving results to database
[File 1] [STEP_5_DATABASE] Database save completed (Duration: 0.12s)
  | Extra: {"segments_saved": 45}
```

#### Pipeline Summary
```
[File 1] [PIPELINE_SUCCESS] Pipeline completed successfully (Duration: 45.23s)
  | Extra: {"total_steps": 5, "file_size": "2.45 MB", "segments_count": 45}
```

## Xem Logs

### Trong Terminal/Celery Worker
Logs sẽ hiển thị trực tiếp trong terminal nơi Celery worker đang chạy.

### Trong Backend Console
Logs upload sẽ hiển thị trong terminal nơi FastAPI server đang chạy.

## Debug vấn đề "Dừng ở 25%"

Nếu quy trình dừng ở 25% (sau Step 1 - Audio Extraction), kiểm tra:

1. **Xem log chi tiết:**
   - Tìm dòng `[STEP_1_AUDIO]` để xem audio extraction có thành công không
   - Tìm dòng `[STEP_2_TRANSCRIBE]` để xem có bắt đầu transcription không

2. **Kiểm tra lỗi:**
   - Tìm các dòng có `ERROR` hoặc `FAILED`
   - Kiểm tra `error_type` và `traceback` trong log

3. **Kiểm tra file:**
   - Xem file audio đã được tạo chưa: `uploads/{file_id}.converted.mp3`
   - Kiểm tra dung lượng file audio

4. **Kiểm tra API:**
   - Xem log `[STEP_2_TRANSCRIBE_API]` để biết Whisper API có được gọi không
   - Kiểm tra thời gian response của Whisper API

## Ví dụ Log khi có lỗi

```
[File 1] [STEP_2_TRANSCRIBE] Starting Whisper transcription
[File 1] [STEP_2_TRANSCRIBE_ERROR] Whisper error: Invalid API key (Duration: 0.45s)
  | Extra: {"error_type": "AuthenticationError"}
[File 1] [PIPELINE_FAILED] Pipeline failed: Invalid API key (Duration: 15.23s)
```

## Cải thiện Performance

Dựa vào logs, bạn có thể:
- So sánh tốc độ xử lý giữa các file
- Xác định bước nào chậm nhất
- Tối ưu hóa các bước chậm

Ví dụ:
- Nếu `transcription_speed` < 1x → Whisper đang chậm hơn thời gian thực
- Nếu `compression_ratio` > 80% → File audio quá lớn, cần tối ưu


