import { useState } from "react"
import type { FormEvent } from "react"
import { createTicket } from "../api/client"
import type { Ticket } from "../api/types"

interface TicketFormProps {
  onCreated: (ticket: Ticket) => void
}

export function TicketForm({ onCreated }: TicketFormProps) {
  const [customerId, setCustomerId] = useState("")
  const [subject, setSubject] = useState("")
  const [body, setBody] = useState("")
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)

    try {
      const ticket = await createTicket({ customer_id: customerId, subject, body })
      onCreated(ticket)
      setCustomerId("")
      setSubject("")
      setBody("")
    } catch {
      setError("Could not submit the ticket. Check that the API is running and try again.")
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <div>
        <label htmlFor="customer_id" className="mb-1 block text-xs font-medium uppercase tracking-wide text-ink-muted">
          Customer ID
        </label>
        <input
          id="customer_id"
          value={customerId}
          onChange={(event) => setCustomerId(event.target.value)}
          required
          maxLength={128}
          placeholder="cust_123"
          className="w-full rounded-md border border-line bg-paper-raised px-3 py-2 text-sm font-mono focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand"
        />
      </div>

      <div>
        <label htmlFor="subject" className="mb-1 block text-xs font-medium uppercase tracking-wide text-ink-muted">
          Subject
        </label>
        <input
          id="subject"
          value={subject}
          onChange={(event) => setSubject(event.target.value)}
          required
          maxLength={512}
          placeholder="App crashes on login"
          className="w-full rounded-md border border-line bg-paper-raised px-3 py-2 text-sm focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand"
        />
      </div>

      <div>
        <label htmlFor="body" className="mb-1 block text-xs font-medium uppercase tracking-wide text-ink-muted">
          Description
        </label>
        <textarea
          id="body"
          value={body}
          onChange={(event) => setBody(event.target.value)}
          required
          rows={4}
          placeholder="Describe what happened, as the customer would write it."
          className="w-full resize-none rounded-md border border-line bg-paper-raised px-3 py-2 text-sm focus:border-brand focus:outline-none focus:ring-1 focus:ring-brand"
        />
      </div>

      {error && <p className="text-sm text-critical">{error}</p>}

      <button
        type="submit"
        disabled={submitting}
        className="rounded-md bg-brand px-4 py-2 text-sm font-medium text-paper-raised transition-colors hover:bg-brand-hover disabled:cursor-not-allowed disabled:opacity-60"
      >
        {submitting ? "Submitting..." : "Submit ticket"}
      </button>
    </form>
  )
}
