"use client"

import React, { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileAudio, Loader2 } from 'lucide-react'
import { Button } from "@/components/ui/button"
import axios from 'axios'
import { API_URL } from '@/lib/api'

export function FileUpload({ projectId, onUploadComplete }: { projectId: number, onUploadComplete: () => void }) {
    const [uploading, setUploading] = useState(false);

    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        setUploading(true);
        for (const file of acceptedFiles) {
            const formData = new FormData();
            formData.append('file', file);
            try {
                await axios.post(`${API_URL}/upload/${projectId}`, formData, {
                    headers: { 'Content-Type': 'multipart/form-data' }
                });
            } catch (error) {
                console.error(`Error uploading ${file.name}`, error);
            }
        }
        setUploading(false);
        onUploadComplete();
    }, [projectId, onUploadComplete]);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: {
            'audio/*': ['.mp3', '.wav', '.m4a'],
            'video/*': ['.mp4', '.mov', '.avi']
        }
    });

    return (
        <div
            {...getRootProps()}
            className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all duration-200
        ${isDragActive 
            ? 'border-[#f97316] bg-orange-50/50 dark:bg-orange-900/10 scale-[1.02]' 
            : 'border-slate-300 dark:border-slate-600 hover:border-[#f97316] hover:bg-slate-50/50 dark:hover:bg-slate-800/50'}`}
        >
            <input {...getInputProps()} />
            <div className="flex flex-col items-center gap-3">
                {uploading ? (
                    <>
                        <Loader2 className="h-12 w-12 animate-spin text-[#f97316]" />
                        <p className="text-base font-semibold text-[#f97316]">Đang tải lên...</p>
                    </>
                ) : (
                    <>
                        <div className="h-16 w-16 rounded-full bg-orange-100 dark:bg-orange-900/20 flex items-center justify-center mb-2">
                            <Upload className="h-8 w-8 text-[#f97316]" />
                        </div>
                        <div>
                            <p className="text-base font-semibold mb-1 text-slate-900 dark:text-white">
                                Kéo thả file vào đây hoặc click để chọn
                            </p>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                Hỗ trợ: MP3, WAV, M4A, MP4, MOV, AVI
                            </p>
                        </div>
                    </>
                )}
            </div>
        </div>
    )
}
