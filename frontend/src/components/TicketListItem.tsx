import clsx from "clsx"
import type { Ticket } from "../api/types"
import { PriorityTag, priorityBorderColor } from "./PriorityTag"
import { StatusBadge } from "./StatusBadge"

interface TicketListItemProps {
  ticket: Ticket
  selected: boolean
  onSelect: (ticket: Ticket) => void
}

export function TicketListItem({ ticket, selected, onSelect }: TicketListItemProps) {
  const latestDecision = ticket.decisions[ticket.decisions.length - 1]

  return (
    <button
      onClick={() => onSelect(ticket)}
      className={clsx(
        "flex w-full items-center gap-3 border-l-4 bg-paper-raised px-4 py-3 text-left transition-colors",
        latestDecision ? priorityBorderColor(latestDecision.priority) : "border-l-line",
        selected ? "bg-brand/5 ring-1 ring-brand/30" : "hover:bg-ink/[0.02]"
      )}
    >
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className="truncate text-sm font-medium text-ink">{ticket.subject}</p>
          {latestDecision && <PriorityTag priority={latestDecision.priority} />}
        </div>
        <p className="mt-0.5 truncate font-mono text-xs text-ink-muted">
          {ticket.customer_id} · {ticket.id.slice(0, 8)}
        </p>
      </div>
      <StatusBadge status={ticket.status} />
    </button>
  )
}
