"use client"

import { Progress } from "@/components/ui/progress"
import { CheckCircle2, Loader2, Circle } from "lucide-react"
import { cn } from "@/lib/utils"

interface ProcessingStep {
  id: string
  label: string
  status: "pending" | "active" | "completed" | "error"
}

interface ProcessingProgressProps {
  status: string
  className?: string
}

const STEPS: ProcessingStep[] = [
  { id: "processing_audio", label: "Trích xuất audio", status: "pending" },
  { id: "transcribing", label: "Chuyển đổi giọng nói", status: "pending" },
  { id: "diarizing", label: "Phân biệt người nói", status: "pending" },
  { id: "refining_text", label: "Sửa chính tả", status: "pending" },
  { id: "analyzing_insights", label: "Phân tích insights", status: "pending" },
]

export function ProcessingProgress({ status, className }: ProcessingProgressProps) {
  const getStepStatus = (stepId: string): "pending" | "active" | "completed" | "error" => {
    const stepIndex = STEPS.findIndex(s => s.id === stepId)
    const currentIndex = STEPS.findIndex(s => s.id === status)
    
    if (currentIndex === -1) {
      if (status === "done") return "completed"
      if (status === "failed") return "error"
      if (status === "uploading") return "pending"
      return "pending"
    }
    
    if (stepIndex < currentIndex) return "completed"
    if (stepIndex === currentIndex) return "active"
    return "pending"
  }

  const getProgress = (): number => {
    if (status === "done") return 100
    if (status === "failed") return 0
    if (status === "uploading") return 0
    
    const currentIndex = STEPS.findIndex(s => s.id === status)
    if (currentIndex === -1) return 0
    
    return ((currentIndex + 1) / STEPS.length) * 100
  }

  const steps = STEPS.map(step => ({
    ...step,
    status: getStepStatus(step.id)
  }))

  return (
    <div className={cn("space-y-4", className)}>
      <div className="space-y-2">
        {steps.map((step, index) => (
          <div key={step.id} className="flex items-center gap-3">
            <div className="flex-shrink-0">
              {step.status === "completed" && (
                <CheckCircle2 className="h-5 w-5 text-green-500" />
              )}
              {step.status === "active" && (
                <Loader2 className="h-5 w-5 text-[#f97316] animate-spin" />
              )}
              {step.status === "pending" && (
                <Circle className="h-5 w-5 text-slate-300 dark:text-slate-600" />
              )}
              {step.status === "error" && (
                <Circle className="h-5 w-5 text-red-500" />
              )}
            </div>
            <div className="flex-1">
              <div className={cn(
                "text-sm font-medium",
                step.status === "active" && "text-[#f97316]",
                step.status === "completed" && "text-green-600 dark:text-green-400",
                step.status === "pending" && "text-slate-400 dark:text-slate-500",
                step.status === "error" && "text-red-600 dark:text-red-400"
              )}>
                {step.label}
              </div>
            </div>
          </div>
        ))}
      </div>
      <Progress value={getProgress()} className="h-2" />
      <div className="text-xs text-center text-muted-foreground">
        {Math.round(getProgress())}% hoàn thành
      </div>
    </div>
  )
}

