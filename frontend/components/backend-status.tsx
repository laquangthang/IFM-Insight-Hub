"use client"

import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2 } from 'lucide-react'
import { Card } from "@/components/ui/card"
import { checkBackendHealth } from '@/lib/api'

export function BackendStatus() {
  const [isOnline, setIsOnline] = useState<boolean | null>(null);

  useEffect(() => {
    const checkStatus = async () => {
      const status = await checkBackendHealth();
      setIsOnline(status);
    };

    checkStatus();
    const interval = setInterval(checkStatus, 5000); // Check every 5 seconds

    return () => clearInterval(interval);
  }, []);

  if (isOnline === null) return null;
  if (isOnline) return null; // Don't show if online

  return (
    <Card className="border-red-200 bg-red-50 p-4 mb-4">
      <div className="flex items-center gap-3">
        <AlertCircle className="h-5 w-5 text-red-600 flex-shrink-0" />
        <div className="flex-1">
          <div className="font-semibold text-red-800 text-sm">Backend chưa kết nối</div>
          <div className="text-xs text-red-600 mt-1">
            Vui lòng khởi động backend server tại <code className="bg-red-100 px-1 rounded">http://localhost:8000</code>
          </div>
          <div className="text-xs text-red-600 mt-2">
            Chạy lệnh: <code className="bg-red-100 px-1 rounded">cd backend && uvicorn main:app --reload</code>
          </div>
        </div>
      </div>
    </Card>
  );
}


