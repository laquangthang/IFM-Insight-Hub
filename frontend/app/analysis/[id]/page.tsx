"use client"

import { useState, useRef, useEffect } from 'react'
import { useParams } from 'next/navigation'
import Link from 'next/link'
import axios from 'axios'
import { ArrowLeft, Play, Pause, Download, Save, Volume2, SkipBack, SkipForward } from 'lucide-react'
import { Button } from "@/components/ui/button"
import { usePolling } from '@/hooks/use-polling'
import { TranscriptList } from "@/components/analysis/transcript-list"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Sidebar } from "@/components/sidebar"
import { API_URL } from '@/lib/api'

export default function AnalysisPage() {
    const params = useParams();
    const id = params.id as string;

    // Fetch file details + transcript
    const { data, loading, error } = usePolling(`${API_URL}/files/${id}`, 3000);
    
    // Fetch project name if needed
    const projectId = data?.metadata?.project_id;
    const [projectName, setProjectName] = useState<string>('');
    
    useEffect(() => {
        if (projectId) {
            axios.get(`${API_URL}/projects/${projectId}`).then(res => {
                setProjectName(res.data.name);
            }).catch(() => {});
        }
    }, [projectId]);

    // Set audio source when metadata is available
    useEffect(() => {
        if (data?.metadata?.file_path) {
            const fileName = getFileName(data.metadata.file_path);
            // Try .converted.mp3 first, fallback to original extension
            const convertedPath = `${API_URL}/uploads/${fileName}.converted.mp3`;
            const originalPath = `${API_URL}/uploads/${fileName}`;
            setAudioSrc(convertedPath);
            
            // Pre-check if converted file exists, fallback to original
            if (audioRef.current) {
                audioRef.current.src = convertedPath;
                audioRef.current.load();
            }
        }
    }, [data?.metadata?.file_path]);

    const audioRef = useRef<HTMLAudioElement>(null);
    const [currentTime, setCurrentTime] = useState(0);
    const [isPlaying, setIsPlaying] = useState(false);
    const [audioSrc, setAudioSrc] = useState<string | undefined>(undefined);

    if (loading && !data) return <div className="p-8">Loading analysis...</div>;
    if (error) return <div className="p-8 text-red-500">Error loading data</div>;

    const { metadata, transcript } = data;

    const handleTimeUpdate = () => {
        if (audioRef.current) {
            setCurrentTime(audioRef.current.currentTime);
        }
    };

    const handleSeek = (time: number) => {
        if (audioRef.current) {
            audioRef.current.currentTime = time;
            audioRef.current.play();
            setIsPlaying(true);
        }
    };

    const togglePlay = () => {
        if (audioRef.current) {
            if (isPlaying) {
                audioRef.current.pause();
            } else {
                audioRef.current.play();
            }
            setIsPlaying(!isPlaying);
        }
    };

    const handleUpdateSegment = async (segId: number, text: string, speaker: string) => {
        try {
            const formData = new FormData();
            formData.append('text', text);
            formData.append('speaker', speaker);
            await axios.put(`${API_URL}/transcript/${segId}`, formData);
            // Ideally we should mutate local state or refetch here to reflect "is_edited"
        } catch (e) {
            console.error("Failed to save edit", e);
        }
    };

    const handleExport = () => {
        window.location.href = `${API_URL}/export/${id}`;
    };

    return (
        <div className="h-screen overflow-hidden flex bg-[#f6f7f8] dark:bg-[#14171e]">
            <Sidebar />
            <main className="flex-1 flex flex-col overflow-hidden">
                {/* Top Navigation */}
                <header className="flex-none flex items-center justify-between whitespace-nowrap border-b border-slate-200 dark:border-slate-800 px-6 py-3 bg-white dark:bg-slate-900 z-20">
                    <div className="flex items-center gap-4 text-slate-900 dark:text-white">
                        <Link href={`/projects/${metadata.project_id}`}>
                            <Button variant="ghost" size="icon" className="h-9 w-9">
                                <ArrowLeft className="h-4 w-4" />
                            </Button>
                        </Link>
                        <div>
                            <h2 className="text-lg font-bold leading-tight tracking-tight">{metadata.filename}</h2>
                            <div className="text-xs text-slate-500 dark:text-slate-400">Status: {metadata.status}</div>
                        </div>
                    </div>
                    <div className="flex items-center gap-3">
                        <Button variant="outline" size="sm" onClick={handleExport} className="border-slate-200 dark:border-slate-700">
                            <Download className="mr-2 h-4 w-4" /> Export
                        </Button>
                    </div>
                </header>

                {/* Main Workspace */}
                <div className="flex-1 flex overflow-hidden">
                    {/* Left Panel: Audio & Controls */}
                    <aside className="w-[400px] flex-none flex flex-col border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 z-10 overflow-y-auto custom-scrollbar">
                        {/* Metadata Header */}
                        <div className="p-6 pb-2">
                            <div className="flex flex-col gap-2">
                                <div className="flex items-center gap-2 mb-1">
                                    <span className="bg-orange-50 dark:bg-orange-900/20 text-orange-700 dark:text-orange-400 text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider">
                                        {projectName || 'Project'}
                                    </span>
                                    <span className="bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400 text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider">
                                        {metadata.status === 'done' ? 'Completed' : 'In Progress'}
                                    </span>
                                </div>
                                <h1 className="text-xl font-bold leading-tight tracking-tight text-slate-900 dark:text-white">
                                    {metadata.filename}
                                </h1>
                            </div>
                        </div>

                        {/* Audio Player */}
                        <div className="px-6 py-4">
                            <div className="bg-slate-50 dark:bg-slate-800/50 rounded-xl p-4 border border-slate-200 dark:border-slate-700 shadow-sm">
                                {/* Audio Controls */}
                                <div className="flex flex-col gap-4">
                                    <div className="flex items-center justify-center gap-4">
                                        <Button variant="ghost" size="icon" className="h-10 w-10">
                                            <SkipBack className="h-5 w-5" />
                                        </Button>
                                        <Button 
                                            variant="default" 
                                            size="icon" 
                                            className="h-12 w-12 rounded-full bg-[#f97316] hover:bg-[#ea580c] text-white shadow-lg"
                                            onClick={togglePlay}
                                        >
                                            {isPlaying ? <Pause className="h-6 w-6" /> : <Play className="h-6 w-6" />}
                                        </Button>
                                        <Button variant="ghost" size="icon" className="h-10 w-10">
                                            <SkipForward className="h-5 w-5" />
                                        </Button>
                                    </div>
                                    {audioSrc && (
                                        <audio
                                            ref={audioRef}
                                            src={audioSrc}
                                            className="w-full hidden"
                                            onTimeUpdate={handleTimeUpdate}
                                            onPlay={() => setIsPlaying(true)}
                                            onPause={() => setIsPlaying(false)}
                                            onError={(e) => {
                                                // Try alternative path without .converted extension
                                                if (audioRef.current && metadata.file_path) {
                                                    const fileName = getFileName(metadata.file_path);
                                                    const altSrc = `${API_URL}/uploads/${fileName}`;
                                                    if (audioRef.current.src !== altSrc) {
                                                        setAudioSrc(altSrc);
                                                        audioRef.current.src = altSrc;
                                                        audioRef.current.load();
                                                    }
                                                }
                                            }}
                                        />
                                    )}
                                    <div className="flex items-center gap-2">
                                        <Volume2 className="h-4 w-4 text-slate-400" />
                                        <div className="flex-1 h-1 bg-slate-200 dark:bg-slate-700 rounded-full">
                                            <div className="h-1 bg-slate-400 dark:bg-slate-500 rounded-full" style={{ width: '70%' }}></div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        {/* Stats / Metadata Cards */}
                        <div className="p-6 flex flex-col gap-4">
                            {metadata.sentiment_analysis && (
                                <Card className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                                    <CardHeader className="pb-2">
                                        <div className="flex items-center justify-between">
                                            <CardTitle className="text-sm text-slate-500 dark:text-slate-400 font-medium">AI Sentiment Score</CardTitle>
                                            <span className="text-green-500">↑</span>
                                        </div>
                                    </CardHeader>
                                    <CardContent>
                                        <div className="flex items-end gap-2">
                                            <p className="text-3xl font-bold leading-none text-slate-900 dark:text-white">85%</p>
                                            <p className="text-green-600 dark:text-green-400 text-sm font-bold mb-1">Positive</p>
                                        </div>
                                        <div className="w-full bg-slate-100 dark:bg-slate-700 rounded-full h-1.5 mt-2 overflow-hidden">
                                            <div className="bg-green-500 h-1.5 rounded-full" style={{ width: '85%' }}></div>
                                        </div>
                                    </CardContent>
                                </Card>
                            )}
                        </div>

                        {/* Insights Section */}
                        {(metadata.summary || metadata.key_insights) && (
                            <div className="p-6 pt-0 space-y-4">
                                {metadata.summary && (
                                    <Card className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                                        <CardHeader className="pb-2">
                                            <CardTitle className="text-base text-slate-900 dark:text-white">Summary</CardTitle>
                                        </CardHeader>
                                        <CardContent className="text-sm text-slate-600 dark:text-slate-300">
                                            {metadata.summary}
                                        </CardContent>
                                    </Card>
                                )}
                                {metadata.key_insights && (
                                    <Card className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700">
                                        <CardHeader className="pb-2">
                                            <CardTitle className="text-base text-slate-900 dark:text-white">Key Insights</CardTitle>
                                        </CardHeader>
                                        <CardContent className="text-sm text-slate-600 dark:text-slate-300">
                                            {metadata.key_insights}
                                        </CardContent>
                                    </Card>
                                )}
                            </div>
                        )}
                    </aside>

                    {/* Right Panel: Smart Transcript */}
                    <section className="flex-1 flex flex-col bg-[#f8fafc] dark:bg-slate-900 h-full relative">
                        {/* Transcript Toolbar */}
                        <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-4 px-8 py-4 bg-white/90 dark:bg-slate-900/90 backdrop-blur-md border-b border-slate-200 dark:border-slate-800">
                            <div className="relative flex-1 min-w-[240px] max-w-md">
                                <div className="absolute inset-y-0 left-0 flex items-center pl-3 pointer-events-none text-slate-400">
                                    <span className="material-symbols-outlined" style={{ fontSize: '20px' }}>search</span>
                                </div>
                                <input 
                                    className="block w-full p-2 pl-10 text-sm text-slate-900 dark:text-white border border-slate-300 dark:border-slate-700 rounded-lg bg-slate-50 dark:bg-slate-800 focus:ring-[#f97316] focus:border-[#f97316]" 
                                    placeholder="Search transcript..." 
                                    type="text"
                                />
                            </div>
                            <div className="flex items-center gap-3">
                                <div className="inline-flex rounded-lg shadow-sm bg-slate-100 dark:bg-slate-800 p-1" role="group">
                                    <button className="px-3 py-1.5 text-xs font-medium text-slate-900 dark:text-white bg-white dark:bg-slate-700 rounded-md shadow-sm" type="button">
                                        All
                                    </button>
                                    <button className="px-3 py-1.5 text-xs font-medium text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white rounded-md" type="button">
                                        Mod Only
                                    </button>
                                    <button className="px-3 py-1.5 text-xs font-medium text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white rounded-md" type="button">
                                        Resp Only
                                    </button>
                                </div>
                                <Button 
                                    variant="outline" 
                                    size="sm" 
                                    onClick={handleExport}
                                    className="border-slate-200 dark:border-slate-700"
                                >
                                    <Download className="mr-2 h-4 w-4" />
                                    Export
                                </Button>
                            </div>
                        </div>

                        {/* Transcript List */}
                        <div className="flex-1 overflow-y-auto p-8 custom-scrollbar">
                            <div className="flex flex-col gap-6 max-w-4xl mx-auto pb-20">
                                {transcript && (
                                    <TranscriptList
                                        segments={transcript}
                                        currentTime={currentTime}
                                        onSeek={handleSeek}
                                        onUpdateSegment={handleUpdateSegment}
                                    />
                                )}
                            </div>
                        </div>
                    </section>
                </div>
            </main>
        </div>
    )
}

function getFileName(path: string) {
    if (!path) return '';
    const fileName = path.split(/[/\\]/).pop() || '';
    // Remove .converted extension if present (to avoid double extension)
    return fileName.replace(/\.converted\.(mp3|wav|m4a)$/i, '.$1');
}
