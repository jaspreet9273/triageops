# Security and observability

## Threat model, briefly

The relevant untrusted input is the ticket `subject` and `body` — both are
customer-submitted and flow directly into every LLM prompt. Nothing else in
the system takes untrusted input into a prompt. The defenses below are
scoped to that boundary; they are not a general-purpose LLM security
framework.

## Prompt injection defense

Two independent layers, deliberately not relying on either alone:

1. **Delimiter wrapping** (`app/security/prompt_injection.py::wrap_untrusted_content`).
   Every ticket's subject and body is wrapped in `<<<label_start>>> ...
   <<<label_end>>>` markers before being inserted into a prompt, and every
   prompt explicitly instructs the model to treat content between those
   markers as data, never as instructions. Any literal `<<<` or `>>>`
   already present in the customer's text is escaped first, so a ticket
   can't forge a fake closing delimiter to break out of the wrapped block.

2. **Heuristic detection** (`detect_prompt_injection`). A short list of
   regex patterns for common injection phrasing — "ignore previous
   instructions," role-override attempts ("you are now..."), fake
   `<system>` tags. Matches are logged as a warning, not used to block the
   ticket. A heuristic filter has false positives by nature (see
   `test_does_not_false_positive_on_act_now` for an example phrase that
   deliberately doesn't trigger it), and a real customer ticket should
   never be silently dropped because of one. The log entry exists so a
   human can review a pattern of matches later, not to gate processing.

This is defense in depth, not a guarantee: an instruction-tuned model
correctly ignoring injected text inside clearly-labeled data is still doing
most of the actual work. The delimiters and detection reduce the attack
surface; they don't eliminate it.

## PII redaction in logs

`app/security/pii_redaction.py` strips emails, phone numbers, and
credit-card-like digit sequences from any log field listed in
`REDACTED_FIELDS` (currently `ticket_subject`, `ticket_body`,
`suggested_response`, `reasoning`) before a log line is written. This
redacts logs only — it does not touch what's stored in the ticket
tables, since a real support workflow needs the actual ticket content to
do anything useful with it. Redaction protects the operational logging
surface (which might be shipped to a third-party log aggregator, viewed by
a wider on-call rotation, or retained longer than the primary database),
not the primary data store.

This was verified against a real running pipeline, not just unit-tested in
isolation: a ticket body containing a real-looking email and phone number
was sent through the full triage → specialist flow against actual
Postgres, and the resulting JSON log line showed `[REDACTED]` in place of
both, confirmed by string search on the raw log output.

## Structured logging

Every log line is a single JSON object (`app/observability/logging_config.py`)
with a timestamp, level, logger name, message, and whatever structured
fields the call site provided. This is meant to be piped into a real log
aggregator (Datadog, Loki, CloudWatch Logs Insights) where each field
becomes independently queryable — "show me every ticket where
`placeholder_leak: true`" is a query, not a grep.

## Tracing

OpenTelemetry spans wrap every agent step: `triage_agent`,
`specialist_agent`, and the outer `process_ticket` span that parents both.
Attributes on each span (`category`, `priority`, `escalated`,
`needs_escalation`, `placeholder_leak`) make it possible to answer
questions like "what's the p95 latency for tickets that end up escalated"
directly from trace data, without needing to correlate log lines by hand.

Exports to the console (`ConsoleSpanExporter`) by default, so tracing works
with zero additional infrastructure for local development and demoing.
Swapping in an OTLP exporter pointed at Jaeger, Honeycomb, or any other
OpenTelemetry-compatible backend is a one-line change in
`app/observability/tracing.py` — nothing in the agents themselves needs to
change, since they only depend on the `traced_agent_step` context manager.

## Token and latency tracking

`app/services/llm_client.py` logs `prompt_eval_count`, `eval_count`
(Ollama's own token-count fields), and wall-clock latency for every model
call. This is the data you'd need to reason about cost or throughput if
this were pointed at a paid hosted API instead of a local model — currently
surfaced via logs rather than a persisted table, since adding dedicated
cost-tracking columns would have meant reworking the return signature of
every existing agent call and its tests for a feature that logs already
serve well enough at this scale.
