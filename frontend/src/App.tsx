import { useCallback, useEffect, useRef, useState } from "react"
import { listTickets } from "./api/client"
import type { Ticket, TicketStatus } from "./api/types"
import { TicketForm } from "./components/TicketForm"
import { TicketList } from "./components/TicketList"
import { TicketChart } from "./components/TicketChart"

const TERMINAL_STATUSES: TicketStatus[] = ["resolved", "escalated"]
const POLL_INTERVAL_MS = 2000

function App() {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const refreshTickets = useCallback(async () => {
    try {
      const fetched = await listTickets()
      setTickets(fetched)
      setLoadError(null)
    } catch {
      setLoadError("Could not reach the TriageOps API. Is it running on localhost:8000?")
    }
  }, [])

  useEffect(() => {
    refreshTickets()
  }, [refreshTickets])

  useEffect(() => {
    const hasInProgressTicket = tickets.some(
      (ticket) => !TERMINAL_STATUSES.includes(ticket.status)
    )

    if (hasInProgressTicket && pollRef.current === null) {
      pollRef.current = setInterval(refreshTickets, POLL_INTERVAL_MS)
    }

    if (!hasInProgressTicket && pollRef.current !== null) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }

    return () => {
      if (pollRef.current !== null) {
        clearInterval(pollRef.current)
        pollRef.current = null
      }
    }
  }, [tickets, refreshTickets])

  function handleCreated(ticket: Ticket) {
    setTickets((current) => [ticket, ...current])
    setSelectedId(ticket.id)
  }

  const selectedTicket = tickets.find((ticket) => ticket.id === selectedId) ?? null

  return (
    <div className="min-h-screen bg-paper">
      <header className="border-b border-line bg-paper-raised px-6 py-4">
        <p className="font-mono text-sm font-semibold uppercase tracking-widest text-ink">
          TriageOps
        </p>
        <p className="text-xs text-ink-muted">Agentic support ticket triage and escalation</p>
      </header>

      <main className="mx-auto grid max-w-6xl grid-cols-1 gap-6 p-6 lg:grid-cols-[360px_1fr]">
        <div className="flex flex-col gap-6">
          <section className="rounded-md border border-line bg-paper-raised p-4">
            <h1 className="mb-4 text-sm font-semibold text-ink">New ticket</h1>
            <TicketForm onCreated={handleCreated} />
          </section>

          <section>
            <h2 className="mb-3 text-sm font-semibold text-ink">
              Tickets {tickets.length > 0 && `(${tickets.length})`}
            </h2>
            {loadError && <p className="mb-3 text-sm text-critical">{loadError}</p>}
            <TicketList tickets={tickets} selectedId={selectedId} onSelect={(t) => setSelectedId(t.id)} />
          </section>
        </div>

        <section className="rounded-md border border-line bg-paper-raised p-6">
          {selectedTicket ? (
            <TicketChart ticket={selectedTicket} />
          ) : (
            <div className="flex h-full min-h-[300px] items-center justify-center">
              <p className="text-sm text-ink-muted">Select a ticket to see its full pipeline.</p>
            </div>
          )}
        </section>
      </main>
    </div>
  )
}

export default App
