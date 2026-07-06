import type { Ticket } from "../api/types"
import { ChartEntry, Field } from "./ChartEntry"
import { PriorityTag, priorityBorderColor } from "./PriorityTag"
import { StatusBadge } from "./StatusBadge"

interface TicketChartProps {
  ticket: Ticket
}

const AWAITING_TRIAGE = new Set(["received"])
const AWAITING_SPECIALIST = new Set(["triaged", "in_specialist_review"])

export function TicketChart({ ticket }: TicketChartProps) {
  const triageDecision = ticket.decisions[0]
  const specialistDecision = ticket.specialist_decisions[0]

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-start justify-between gap-4 border-b border-line pb-4">
        <div>
          <h2 className="text-lg font-semibold text-ink">{ticket.subject}</h2>
          <p className="mt-0.5 font-mono text-xs text-ink-muted">
            {ticket.customer_id} · {ticket.id}
          </p>
        </div>
        <StatusBadge status={ticket.status} />
      </div>

      <ChartEntry
        label="Ticket received"
        timestamp={ticket.created_at}
        accentClassName="border-l-line"
      >
        <p className="whitespace-pre-wrap text-ink-muted">{ticket.body}</p>
      </ChartEntry>

      {triageDecision ? (
        <ChartEntry
          label={`Triage · ${triageDecision.agent_name}`}
          timestamp={triageDecision.created_at}
          accentClassName={priorityBorderColor(triageDecision.priority)}
        >
          <div className="flex flex-wrap items-center gap-2 mb-3">
            <PriorityTag priority={triageDecision.priority} />
            <span className="rounded-sm bg-ink/5 px-2 py-0.5 font-mono text-xs uppercase tracking-wide text-ink-muted">
              {triageDecision.category}
            </span>
          </div>
          <Field label="Sentiment">{triageDecision.sentiment}</Field>
          <Field label="Confidence">{(triageDecision.confidence * 100).toFixed(0)}%</Field>
          <Field label="Suggested team">{triageDecision.suggested_team}</Field>
          <Field label="Reasoning">{triageDecision.reasoning}</Field>
        </ChartEntry>
      ) : (
        <ChartEntry label="Triage" accentClassName="border-l-line">
          <p className="animate-pulse-soft text-ink-muted">Waiting on triage agent...</p>
        </ChartEntry>
      )}

      {specialistDecision ? (
        <ChartEntry
          label={`Specialist review · ${specialistDecision.agent_name}`}
          timestamp={specialistDecision.created_at}
          accentClassName="border-l-brand"
        >
          <Field label="Team">{specialistDecision.team}</Field>
          <Field label="Confidence">{(specialistDecision.confidence * 100).toFixed(0)}%</Field>
          <Field label="Needs escalation">{specialistDecision.needs_escalation ? "Yes" : "No"}</Field>
          <div className="mt-3 rounded-md bg-paper px-3 py-2">
            <p className="mb-1 font-mono text-xs uppercase tracking-wide text-ink-muted">
              Suggested response
            </p>
            <p className="whitespace-pre-wrap text-ink">{specialistDecision.suggested_response}</p>
          </div>
        </ChartEntry>
      ) : AWAITING_SPECIALIST.has(ticket.status) ? (
        <ChartEntry label="Specialist review" accentClassName="border-l-line">
          <p className="animate-pulse-soft text-ink-muted">Waiting on specialist agent...</p>
        </ChartEntry>
      ) : null}

      {ticket.status === "resolved" && (
        <div className="rounded-md bg-low-bg px-4 py-3">
          <p className="text-sm font-medium text-low">
            Resolved. The suggested response above is ready to send.
          </p>
        </div>
      )}

      {ticket.status === "escalated" && (
        <div className="rounded-md bg-critical-bg px-4 py-3">
          <p className="text-sm font-medium text-critical">
            Escalated to a human agent.
          </p>
        </div>
      )}

      {AWAITING_TRIAGE.has(ticket.status) && (
        <p className="animate-pulse-soft font-mono text-xs text-ink-muted">Processing...</p>
      )}
    </div>
  )
}
