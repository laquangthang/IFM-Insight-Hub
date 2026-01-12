"use client"

import React, { useEffect, useRef, useState, useMemo } from 'react'
import { cn } from "@/lib/utils"
import { User, Mic } from 'lucide-react'

interface TranscriptSegment {
    id: number
    speaker_label: string
    start_time: number
    end_time: number
    text_content: string
    is_edited: boolean
}

interface TranscriptListProps {
    segments: TranscriptSegment[]
    currentTime: number
    onSeek: (time: number) => void
    onUpdateSegment: (id: number, text: string, speaker: string) => void
}

export function TranscriptList({ segments, currentTime, onSeek, onUpdateSegment }: TranscriptListProps) {
    const scrollRef = useRef<HTMLDivElement>(null);
    const [isUserScrolling, setIsUserScrolling] = useState(false);
    const scrollingTimeout = useRef<NodeJS.Timeout | null>(null);

    // Memoize active segment to avoid needless calculations
    const activeSegmentId = useMemo(() => {
        // Optimization: Binary search could be better for huge lists, but linear is fine for <1000 items
        const seg = segments.find(s => currentTime >= s.start_time && currentTime < s.end_time);
        return seg ? seg.id : -1;
    }, [currentTime, segments]);

    // Handle auto-scroll with "User vs Auto" conflict resolution
    useEffect(() => {
        if (activeSegmentId !== -1 && !isUserScrolling && scrollRef.current) {
            const el = document.getElementById(`segment-${activeSegmentId}`);
            if (el) {
                el.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }
    }, [activeSegmentId, isUserScrolling]);

    // Handle user scroll interaction
    const handleScroll = () => {
        setIsUserScrolling(true);

        // Reset "User Scrolling" state after 3 seconds of inactivity
        if (scrollingTimeout.current) {
            clearTimeout(scrollingTimeout.current);
        }

        scrollingTimeout.current = setTimeout(() => {
            setIsUserScrolling(false);
        }, 3000);
    };

    return (
        <div
            className="flex flex-col space-y-6 h-full overflow-y-auto"
            ref={scrollRef}
            onScroll={handleScroll}
        >
            {segments.map((segment) => {
                const isActive = segment.id === activeSegmentId;
                const isMod = segment.speaker_label === "Mod";

                return (
                    <div
                        key={segment.id}
                        id={`segment-${segment.id}`}
                        className={cn(
                            "flex gap-4 group",
                            isMod ? "" : "ml-8 md:ml-16" // Resp indented
                        )}
                        onClick={() => onSeek(segment.start_time)}
                    >
                        {/* Avatar - Mod (left) */}
                        {isMod && (
                            <div className="flex-shrink-0 mt-1">
                                <div className="size-10 rounded-lg bg-slate-200 dark:bg-slate-700 flex items-center justify-center border border-slate-300 dark:border-slate-600">
                                    <User className="h-5 w-5 text-slate-600 dark:text-slate-300" />
                                </div>
                            </div>
                        )}

                        {/* Message Content */}
                        <div className={cn(
                            "flex-1 min-w-0",
                            isMod ? "" : "flex flex-col items-end"
                        )}>
                            {/* Header: Speaker + Time */}
                            <div className={cn(
                                "flex items-center gap-2 mb-1",
                                isMod ? "" : "w-full justify-end"
                            )}>
                                {isMod ? (
                                    <>
                                        <span className="text-sm font-bold text-slate-900 dark:text-white">
                                            {segment.speaker_label}
                                        </span>
                                        <span className="text-xs text-slate-400 dark:text-slate-500 font-mono">
                                            {formatTime(segment.start_time)}
                                        </span>
                                    </>
                                ) : (
                                    <>
                                        <span className="text-xs text-slate-400 dark:text-slate-500 font-mono">
                                            {formatTime(segment.start_time)}
                                        </span>
                                        <span className="text-sm font-bold text-slate-900 dark:text-white">
                                            {segment.speaker_label}
                                        </span>
                                    </>
                                )}
                            </div>

                            {/* Message Bubble */}
                            <div
                                className={cn(
                                    "relative rounded-2xl p-4 cursor-pointer border transition-all shadow-sm group-hover:shadow-md",
                                    isActive
                                        ? "ring-2 ring-[#f97316] ring-offset-2 scale-[1.01] shadow-md z-10"
                                        : "",
                                    isMod
                                        ? "bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 rounded-tl-none text-slate-700 dark:text-slate-300 leading-relaxed text-[15px]"
                                        : cn(
                                            "bg-orange-50/50 dark:bg-orange-900/10 border-l-[4px] border-[#f97316] rounded-r-xl rounded-tl-xl text-slate-900 dark:text-white font-medium leading-relaxed text-[16px]",
                                            isActive && "bg-orange-100/70 dark:bg-orange-900/20"
                                          )
                                )}
                            >
                                {/* Active Indicator for Resp */}
                                {isActive && !isMod && (
                                    <div className="absolute -left-[5px] top-0 bottom-0 w-[4px] bg-[#f97316] shadow-[0_0_10px_rgba(249,115,22,0.5)] animate-pulse rounded-l-sm"></div>
                                )}

                                {/* Editable Content */}
                                <p
                                    className={cn(
                                        "outline-none focus:bg-yellow-50/50 dark:focus:bg-yellow-900/20 focus:px-1 -mx-1 rounded",
                                        isMod ? "text-[15px]" : "text-[16px] relative z-10"
                                    )}
                                    contentEditable
                                    suppressContentEditableWarning
                                    onBlur={(e) => {
                                        const newText = e.currentTarget.textContent || "";
                                        if (newText !== segment.text_content) {
                                            onUpdateSegment(segment.id, newText, segment.speaker_label);
                                        }
                                    }}
                                    onClick={(e) => e.stopPropagation()}
                                >
                                    {segment.text_content}
                                </p>

                                {/* Edit Button */}
                                <button
                                    aria-label="Edit text"
                                    className={cn(
                                        "absolute opacity-0 group-hover:opacity-100 text-slate-400 hover:text-[#f97316] transition-all p-1 rounded-md hover:bg-slate-50 dark:hover:bg-slate-700",
                                        isMod ? "top-2 right-2" : "top-2 left-2"
                                    )}
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        // Focus on contentEditable
                                        const p = e.currentTarget.parentElement?.querySelector('p[contenteditable]') as HTMLElement;
                                        if (p) {
                                            p.focus();
                                            const range = document.createRange();
                                            range.selectNodeContents(p);
                                            range.collapse(false);
                                            const sel = window.getSelection();
                                            sel?.removeAllRanges();
                                            sel?.addRange(range);
                                        }
                                    }}
                                >
                                    <span className="material-symbols-outlined" style={{ fontSize: '16px' }}>edit</span>
                                </button>
                            </div>
                        </div>

                        {/* Avatar - Resp (right) */}
                        {!isMod && (
                            <div className="flex-shrink-0 mt-1">
                                <div className={cn(
                                    "size-10 rounded-full flex items-center justify-center border-2",
                                    isActive
                                        ? "bg-orange-100 dark:bg-orange-900/30 border-orange-200 dark:border-orange-800"
                                        : "bg-orange-50 dark:bg-orange-900/10 border-orange-100 dark:border-orange-900/30 grayscale opacity-70 group-hover:grayscale-0 group-hover:opacity-100 transition-all"
                                )}>
                                    <Mic className="h-5 w-5 text-[#f97316]" />
                                </div>
                            </div>
                        )}
                    </div>
                )
            })}

            {/* Spacer for bottom scrolling */}
            <div className="h-32" />
        </div>
    )
}

function formatTime(seconds: number) {
    const min = Math.floor(seconds / 60);
    const sec = Math.floor(seconds % 60);
    return `${min}:${sec.toString().padStart(2, '0')}`;
}
