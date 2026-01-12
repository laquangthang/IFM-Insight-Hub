# Tối ưu Rate Limits (RPM/RPD)

## Vấn đề
- **RPM (Requests Per Minute)**: 4/5 (80% usage) - gần đạt giới hạn
- **RPD (Requests Per Day)**: 11/20 (55% usage)
- Model: `gemini-2.5-flash`

## Giải pháp đã triển khai

### 1. Làm Insights Optional ⭐ QUAN TRỌNG
Insights (summary, key insights, sentiment) là phần **phụ**, transcript là phần **chính**.

**Cách tắt Insights:**
```env
# Trong file backend/.env
ENABLE_INSIGHTS=false
```

Khi tắt, hệ thống sẽ:
- ✅ Vẫn tạo transcript đầy đủ
- ✅ Vẫn có diarization (Mod/Resp)
- ✅ Vẫn có text refinement (sửa chính tả)
- ❌ Bỏ qua insights extraction (tiết kiệm 1 API call)

**Tiết kiệm:** 1 request/file (từ 3 requests → 2 requests)

### 2. Tăng Batch Size cho Text Refinement
- **Trước:** 20 segments/chunk → nhiều API calls
- **Sau:** 50 segments/chunk → giảm 60% số requests

**Ví dụ:** File có 100 segments
- Trước: 5 API calls (100/20)
- Sau: 2 API calls (100/50)
- **Tiết kiệm:** 3 requests

### 3. Rate Limiting giữa các Requests
- Thêm delay 12 giây giữa các requests trong text refinement
- Đảm bảo không vượt quá 5 RPM (1 request/12 giây)

### 4. Giảm Token Usage
- **Speaker Mapping:** Giảm từ 500 chars → 300 chars mỗi speaker
- **Insights:** Giảm từ 30,000 chars → 20,000 chars

## Ước tính tiết kiệm

### Trước tối ưu (mỗi file):
1. Speaker Mapping: 1 request
2. Text Refinement: ~5 requests (100 segments / 20)
3. Insights: 1 request
**Tổng: ~7 requests/file**

### Sau tối ưu (mỗi file):
1. Speaker Mapping: 1 request
2. Text Refinement: ~2 requests (100 segments / 50) + delays
3. Insights: 0-1 request (optional)
**Tổng: 3-4 requests/file**

**Tiết kiệm: 43-57% số requests**

## Khuyến nghị

### Nếu RPM gần đạt giới hạn (4/5):
```env
ENABLE_INSIGHTS=false
```
Chỉ cần transcript, không cần insights.

### Nếu RPD gần đạt giới hạn (18/20):
- Tắt insights cho các file không quan trọng
- Hoặc xử lý ít file hơn trong ngày

### Monitoring
Xem logs để theo dõi:
- Số API calls mỗi file
- Thời gian giữa các requests
- Rate limit errors (nếu có)

## Workflow ưu tiên

**Phần CHÍNH (luôn có):**
1. ✅ Transcription (OpenAI GPT-4o)
2. ✅ Diarization (Gemini - 1 call)
3. ✅ Text Refinement (Gemini - 2-3 calls)

**Phần PHỤ (có thể tắt):**
4. ⚠️ Insights (Gemini - 1 call) - **OPTIONAL**

## Cấu hình mặc định

Mặc định `ENABLE_INSIGHTS=true` để giữ tính năng đầy đủ.
Nếu gặp rate limit, đặt `ENABLE_INSIGHTS=false` trong `.env`.


