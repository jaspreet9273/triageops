import clsx from "clsx"
import type { TicketPriority } from "../api/types"

const PRIORITY_STYLES: Record<TicketPriority, string> = {
  critical: "bg-critical-bg text-critical",
  high: "bg-high-bg text-high",
  medium: "bg-medium-bg text-medium",
  low: "bg-low-bg text-low",
}

interface PriorityTagProps {
  priority: TicketPriority
}

export function PriorityTag({ priority }: PriorityTagProps) {
  return (
    <span
      className={clsx(
        "inline-flex items-center rounded-sm px-2 py-0.5 font-mono text-xs font-medium uppercase tracking-wide",
        PRIORITY_STYLES[priority]
      )}
    >
      {priority}
    </span>
  )
}

export function priorityBorderColor(priority: TicketPriority): string {
  const colors: Record<TicketPriority, string> = {
    critical: "border-l-critical",
    high: "border-l-high",
    medium: "border-l-medium",
    low: "border-l-low",
  }
  return colors[priority]
}
