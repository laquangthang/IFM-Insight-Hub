# IFM Insight Hub

Automated Market Research Audio Analysis Tool.

## Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **Redis** (running on localhost:6379 or via Docker)
- **FFmpeg** (installed and in system PATH)

## Setup

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows
.\venv\Scripts\activate
# Mac/Linux
source venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file in `backend/`:
```env
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=AIzaSyBq3seUCSg3cZDR1XN-QOFx4_-hqfiKH4s
HUGGINGFACE_TOKEN=your_huggingface_token
REDIS_URL=redis://localhost:6379/0

# Optional: Set to false to disable insights extraction and save API calls
# Transcript is always generated regardless of this setting
ENABLE_INSIGHTS=true
```

> **Note:** You need a HuggingFace token to access Pyannote.audio models for acoustic diarization. Get one at https://huggingface.co/settings/tokens

> **Note:** 
> - The Gemini API key has been tested and verified. Make sure to replace the OpenAI API key with your own.
> - **Rate Limit Optimization**: Set `ENABLE_INSIGHTS=false` if you hit rate limits. Transcript (the main feature) will still be generated.

Run the server:
```bash
# Terminal 1: API
uvicorn main:app --reload

# Terminal 2: Celery Worker
celery -A celery_worker worker --loglevel=info --pool=solo
```
> [!IMPORTANT]
> **Windows Users:** You MUST use the `--pool=solo` flag when running Celery, otherwise it will not process tasks correctly.
> Example: `celery -A celery_worker worker --loglevel=info --pool=solo`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Architecture

- **Backend**: FastAPI
- **Queue**: Celery + Redis
- **Database**: SQLite
- **AI**: OpenAI Whisper (STT) + Pyannote.audio (Acoustic Diarization) + Gemini 2.5 Flash (Role Mapping/Insights)
- **Frontend**: Next.js 14 + Shadcn/UI

## Workflow

1. **Upload Files**: Drag & drop or select audio/video files
2. **Process**: Click "Bắt đầu xử lý" button to start analysis
3. **Monitor Progress**: Real-time progress bar shows processing steps:
   - Trích xuất audio (Extract audio)
   - Chuyển đổi giọng nói (Transcribe)
   - Phân biệt người nói (Diarization)
   - Phân tích insights (Analyze insights)
4. **Review & Export**: View transcript, edit if needed, export as DOCX or JSON
