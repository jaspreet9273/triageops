import type { Ticket, TicketCreatePayload } from "./types"

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.text()
    throw new ApiError(body || response.statusText, response.status)
  }
  return response.json() as Promise<T>
}

export async function createTicket(payload: TicketCreatePayload): Promise<Ticket> {
  const response = await fetch(`${API_BASE_URL}/tickets`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  })
  return handleResponse<Ticket>(response)
}

export async function listTickets(): Promise<Ticket[]> {
  const response = await fetch(`${API_BASE_URL}/tickets`)
  return handleResponse<Ticket[]>(response)
}

export async function getTicket(ticketId: string): Promise<Ticket> {
  const response = await fetch(`${API_BASE_URL}/tickets/${ticketId}`)
  return handleResponse<Ticket>(response)
}
