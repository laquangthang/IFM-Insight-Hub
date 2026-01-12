"use client"

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { FileUpload } from "@/components/file-upload"
import { ProcessingProgress } from "@/components/processing-progress"
import { Sidebar } from "@/components/sidebar"
import { ArrowLeft, FileText, CheckCircle, Clock, AlertCircle, Loader2, Trash2, Download, FileJson, Play, Circle } from 'lucide-react'
import axios from 'axios'
import { usePolling } from '@/hooks/use-polling'
import { BackendStatus } from "@/components/backend-status"
import { API_URL } from '@/lib/api'

export default function ProjectPage() {
    const params = useParams();
    const id = params.id;
    const { data: project, loading, error, refetch } = usePolling(`${API_URL}/projects/${id}`, 2000);

    const handleDelete = async (fileId: number) => {
        if (!confirm("Bạn có chắc muốn xóa file này?")) return;
        try {
            await axios.delete(`${API_URL}/files/${fileId}`);
            refetch(); // Reload list
        } catch (e) {
            alert("Không thể xóa file");
        }
    };

    const handleProcess = async (fileId: number) => {
        try {
            await axios.post(`${API_URL}/files/${fileId}/process`);
            refetch(); // Reload to show updated status
        } catch (e: any) {
            const message = e.response?.data?.detail || "Không thể bắt đầu xử lý file";
            alert(message);
        }
    };

    const getStatusLabel = (status: string): string => {
        const labels: Record<string, string> = {
            'uploading': 'Đã tải lên',
            'processing_audio': 'Đang trích xuất audio',
            'transcribing': 'Đang chuyển đổi giọng nói',
            'diarizing': 'Đang phân biệt người nói',
            'refining_text': 'Đang sửa chính tả',
            'analyzing_insights': 'Đang phân tích insights',
            'done': 'Hoàn thành',
            'failed': 'Thất bại'
        };
        return labels[status] || status;
    };

    if (loading && !project) return <div className="p-8">Đang tải...</div>;
    if (error) return <div className="p-8 text-red-500">Lỗi khi tải dự án</div>;

    return (
        <div className="h-screen overflow-hidden flex bg-[#f6f7f8] dark:bg-[#14171e]">
            <Sidebar />
            <main className="flex-1 h-full overflow-y-auto">
                <div className="max-w-[1200px] mx-auto px-8 py-8">
                    <BackendStatus />
                    
                    {/* Page Header */}
                    <header className="flex flex-wrap items-center justify-between gap-4 mb-8">
                        <div>
                            <div className="flex items-center gap-2 mb-2">
                                <Link href="/" className="text-sm text-slate-500 dark:text-slate-400 hover:text-[#f97316] flex items-center gap-1">
                                    <ArrowLeft className="h-4 w-4" /> Quay lại
                                </Link>
                            </div>
                            <h1 className="text-3xl font-bold text-slate-900 dark:text-white tracking-tight">{project.name}</h1>
                            <p className="text-slate-500 dark:text-slate-400 mt-1">
                                Quản lý và xử lý files trong dự án này
                            </p>
                        </div>
                    </header>

                    <div className="grid gap-6 md:grid-cols-3 mb-8">
                        <Card className="md:col-span-2 bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                            <CardHeader>
                                <CardTitle className="text-xl text-slate-900 dark:text-white">Danh sách Files</CardTitle>
                            </CardHeader>
                            <CardContent>
                        <div className="space-y-4">
                            {project.files && project.files.length > 0 ? (
                                project.files.map((file: any) => (
                                    <Card key={file.id} className="overflow-hidden">
                                        <div className="p-4">
                                            <div className="flex items-start justify-between gap-4 mb-4">
                                                <div className="flex items-start gap-3 flex-1">
                                                    <FileText className="h-5 w-5 text-blue-500 mt-0.5" />
                                                    <div className="flex-1 min-w-0">
                                                        <div className="font-semibold text-base mb-1 truncate">{file.filename}</div>
                                                        <div className="text-xs text-muted-foreground">
                                                            {file.status === 'failed' ? (
                                                                <div className="text-red-500 flex flex-col gap-1">
                                                                    <div className="flex items-center gap-1">
                                                                        <AlertCircle className="h-3 w-3" />
                                                                        <span>Thất bại</span>
                                                                    </div>
                                                                    {file.error_message && (
                                                                        <span className="text-[10px] break-all max-w-[300px] leading-tight">
                                                                            {file.error_message}
                                                                        </span>
                                                                    )}
                                                                </div>
                                                            ) : file.status === 'done' ? (
                                                                <div className="flex items-center gap-1 text-green-600">
                                                                    <CheckCircle className="h-3 w-3" />
                                                                    <span>Hoàn thành</span>
                                                                </div>
                                                            ) : file.status === 'uploading' ? (
                                                                <div className="flex items-center gap-1 text-gray-500">
                                                                    <Circle className="h-3 w-3" />
                                                                    <span>Đã tải lên - Chờ xử lý</span>
                                                                </div>
                                                            ) : (
                                                                <div className="flex items-center gap-1 text-blue-600">
                                                                    <Loader2 className="h-3 w-3 animate-spin" />
                                                                    <span className="capitalize">{getStatusLabel(file.status)}</span>
                                                                </div>
                                                            )}
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>

                                            {/* Progress Bar for processing files */}
                                            {(file.status === 'processing_audio' || file.status === 'transcribing' || 
                                              file.status === 'diarizing' || file.status === 'refining_text' || 
                                              file.status === 'analyzing_insights') && (
                                                <div className="mb-4">
                                                    <ProcessingProgress status={file.status} />
                                                </div>
                                            )}

                                            {/* Action Buttons */}
                                            <div className="flex items-center gap-2 flex-wrap">
                                                {file.status === 'uploading' && (
                                                    <Button 
                                                        onClick={() => handleProcess(file.id)}
                                                        size="sm"
                                                        className="bg-[#f97316] hover:bg-[#ea580c] text-white"
                                                    >
                                                        <Play className="h-4 w-4 mr-2" />
                                                        Bắt đầu xử lý
                                                    </Button>
                                                )}
                                                {file.status === 'failed' && (
                                                    <Button 
                                                        onClick={() => handleProcess(file.id)}
                                                        variant="outline"
                                                        size="sm"
                                                    >
                                                        <Play className="h-4 w-4 mr-2" />
                                                        Thử lại
                                                    </Button>
                                                )}
                                                {file.status === 'done' && (
                                                    <>
                                                        <a href={`${API_URL}/export/${file.id}`} target="_blank">
                                                            <Button variant="outline" size="sm">
                                                                <Download className="h-4 w-4 mr-1" /> DOCX
                                                            </Button>
                                                        </a>
                                                        <a href={`${API_URL}/export/json/${file.id}`} target="_blank">
                                                            <Button variant="outline" size="sm">
                                                                <FileJson className="h-4 w-4 mr-1" /> JSON
                                                            </Button>
                                                        </a>
                                                        <Link href={`/analysis/${file.id}`}>
                                                            <Button variant="default" size="sm">
                                                                Phân tích
                                                            </Button>
                                                        </Link>
                                                    </>
                                                )}
                                                <Button 
                                                    variant="ghost" 
                                                    size="icon" 
                                                    onClick={() => handleDelete(file.id)} 
                                                    className="text-muted-foreground hover:text-red-600 ml-auto"
                                                >
                                                    <Trash2 className="h-4 w-4" />
                                                </Button>
                                            </div>
                                        </div>
                                    </Card>
                                ))
                            ) : (
                                <div className="text-center text-muted-foreground py-12">
                                    <FileText className="h-12 w-12 mx-auto mb-3 opacity-50" />
                                    <p>Chưa có file nào được tải lên</p>
                                </div>
                            )}
                        </div>
                    </CardContent>
                </Card>

                        <Card className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                            <CardHeader>
                                <CardTitle className="text-xl text-slate-900 dark:text-white">Tải file lên</CardTitle>
                            </CardHeader>
                            <CardContent>
                                <FileUpload projectId={Number(id)} onUploadComplete={() => refetch()} />
                            </CardContent>
                        </Card>
                    </div>
                </div>
            </main>
        </div>
    )
}
