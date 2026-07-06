import type { Ticket } from "../api/types"
import { TicketListItem } from "./TicketListItem"

interface TicketListProps {
  tickets: Ticket[]
  selectedId: string | null
  onSelect: (ticket: Ticket) => void
}

export function TicketList({ tickets, selectedId, onSelect }: TicketListProps) {
  if (tickets.length === 0) {
    return (
      <div className="rounded-md border border-dashed border-line px-4 py-8 text-center">
        <p className="text-sm text-ink-muted">No tickets yet. Submit one to see it move through the pipeline.</p>
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-2">
      {tickets.map((ticket) => (
        <TicketListItem
          key={ticket.id}
          ticket={ticket}
          selected={ticket.id === selectedId}
          onSelect={onSelect}
        />
      ))}
    </div>
  )
}
