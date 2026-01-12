# Hướng dẫn khởi động nhanh

## Lỗi "ERR_CONNECTION_REFUSED"

Nếu bạn thấy lỗi này, có nghĩa là **Backend server chưa được khởi động**.

## Cách khởi động Backend

### Cách 1: Sử dụng script tự động (Khuyến nghị)

```bash
# Windows
start_dev.bat

# Mac/Linux  
./start_dev.sh
```

### Cách 2: Khởi động thủ công

**Terminal 1 - Backend API:**
```bash
cd backend
.\venv\Scripts\activate  # Windows
# hoặc
source venv/bin/activate  # Mac/Linux

uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Celery Worker:**
```bash
cd backend
.\venv\Scripts\activate  # Windows
# hoặc
source venv/bin/activate  # Mac/Linux

celery -A celery_worker worker --loglevel=info --pool=solo
```

**Terminal 3 - Redis (nếu chưa chạy):**
```bash
# Windows - Sử dụng redis_bin
cd redis_bin
redis-server.exe redis.windows.conf

# Mac/Linux - Sử dụng Docker
docker-compose up redis
```

**Terminal 4 - Frontend:**
```bash
cd frontend
npm run dev
```

## Kiểm tra Backend đã chạy

Mở trình duyệt và truy cập:
- API: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

Nếu thấy trang Swagger UI hoặc `{"status":"ok"}` thì backend đã chạy thành công!

## Thứ tự khởi động

1. ✅ Redis (nếu chưa chạy)
2. ✅ Backend API (uvicorn)
3. ✅ Celery Worker
4. ✅ Frontend (npm run dev)

## Lưu ý

- Backend phải chạy trên cổng **8000**
- Frontend phải chạy trên cổng **3000**
- Redis phải chạy trên cổng **6379**


