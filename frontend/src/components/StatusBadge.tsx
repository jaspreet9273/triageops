import clsx from "clsx"
import type { TicketStatus } from "../api/types"

const STATUS_LABELS: Record<TicketStatus, string> = {
  received: "Received",
  triaged: "Triaged",
  in_specialist_review: "In specialist review",
  escalated: "Escalated",
  resolved: "Resolved",
}

const STATUS_STYLES: Record<TicketStatus, string> = {
  received: "bg-ink/10 text-ink-muted",
  triaged: "bg-brand/10 text-brand",
  in_specialist_review: "bg-brand/10 text-brand",
  escalated: "bg-critical-bg text-critical",
  resolved: "bg-low-bg text-low",
}

const IN_PROGRESS_STATUSES: TicketStatus[] = ["received", "triaged", "in_specialist_review"]

interface StatusBadgeProps {
  status: TicketStatus
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const inProgress = IN_PROGRESS_STATUSES.includes(status)

  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium",
        STATUS_STYLES[status]
      )}
    >
      {inProgress && (
        <span className="h-1.5 w-1.5 rounded-full bg-current animate-pulse-soft" />
      )}
      {STATUS_LABELS[status]}
    </span>
  )
}
