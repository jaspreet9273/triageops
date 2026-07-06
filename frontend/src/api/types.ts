export type TicketCategory = "technical" | "billing" | "account" | "general"

export type TicketPriority = "low" | "medium" | "high" | "critical"

export type TicketStatus =
  | "received"
  | "triaged"
  | "in_specialist_review"
  | "escalated"
  | "resolved"

export interface TriageDecision {
  id: string
  agent_name: string
  category: TicketCategory
  priority: TicketPriority
  sentiment: string
  confidence: number
  reasoning: string
  suggested_team: string
  escalated: boolean
  created_at: string
}

export interface SpecialistDecision {
  id: string
  agent_name: string
  team: string
  suggested_response: string
  confidence: number
  reasoning: string
  needs_escalation: boolean
  created_at: string
}

export interface Ticket {
  id: string
  customer_id: string
  subject: string
  body: string
  status: TicketStatus
  created_at: string
  decisions: TriageDecision[]
  specialist_decisions: SpecialistDecision[]
}

export interface TicketCreatePayload {
  customer_id: string
  subject: string
  body: string
}
