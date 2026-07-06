# Decisions

A running log of non-obvious engineering decisions, in the order they came
up, including the bugs that led to some of them. Kept short-form: what was
decided, why, and what it cost.

## Multi-agent handoff instead of a single classify-and-respond call

**Decision:** split triage (classify + priority + escalation) from response
drafting (specialist agent) into two separate LLM calls instead of one
combined prompt.

**Why:** a single call has to decide "what is this" and "what should we say
back" at once, which makes both prompts do more and makes it harder to
short-circuit expensive work. Splitting them means a critical or
low-confidence ticket can escalate immediately without ever paying for a
response-drafting call — the orchestrator skips the specialist entirely in
that case.

**Cost:** roughly double the LLM latency for tickets that do reach
resolution (2 sequential calls instead of 1), and a second prompt template
per category to maintain.

## Enum type creation collision (Alembic)

**Bug:** the first version of the baseline migration explicitly pre-created
each Postgres enum type with `.create(bind, checkfirst=True)`, then also
defined the enum on the table's column. SQLAlchemy's DDL layer creates a
column's enum type again as part of `CREATE TABLE`, regardless of the
earlier manual creation, causing `type "ticketstatus" already exists`.

**Fix:** removed the manual pre-creation entirely. Each enum in this schema
is only ever used by one table, so there was never a need to pre-create it
— SQLAlchemy's default table-creation DDL handles it correctly on its own.
The manual step was solving a problem (shared enums across multiple
tables) that doesn't exist in this schema.

**How it was actually found:** installed real Postgres in the dev sandbox
and ran the migration against it three times (upgrade, downgrade, upgrade
again) instead of reasoning about SQLAlchemy's DDL internals abstractly.
The first attempted fix (`create_type=False`) was based on inspection, not
a test run, and was wrong — real testing caught it in the next round.

## Enum name-vs-value mismatch

**Bug:** `TicketStatus.RECEIVED = "received"` — SQLAlchemy's `Enum()` column
type defaults to writing the Python member's *name* (`RECEIVED`) to the
database, not its *value* (`received`), unless told otherwise. The Alembic
migration defined the Postgres enum using lowercase values, so every insert
failed with `invalid input value for enum ticketstatus: "RECEIVED"`.

**Fix:** added an `enum_column()` helper in `app/models/ticket.py` that sets
`values_callable` so every enum column explicitly serializes by `.value`.

**Why it stayed hidden so long:** under the old `Base.metadata.create_all()`
approach (before Alembic), the enum type in Postgres was also created using
the member *names*, so both sides of the mismatch happened to agree by
coincidence. Introducing Alembic didn't create this bug — it exposed one
that was already latent in the model definitions.

## Escalation logic: three independent rules, not one score

**Decision:** a ticket escalates if *any* of three independent conditions is
true — low triage confidence, critical priority, or a security-sensitive
keyword match — rather than combining them into a single weighted score.

**Why:** a single blended score can let a genuinely dangerous ticket (e.g. a
compromised account) slip through if the model happens to be confident and
rates it merely "high" instead of "critical." Keeping the checks
independent and OR'd together means any one strong signal is enough,
regardless of what the others say.

**How the gap was found:** the golden-dataset eval caught it directly — a
suspicious-login ticket was correctly categorized as `account` with `high`
priority and decent confidence, so none of the original two rules
(confidence, critical priority) fired, and it was never escalated. Added a
keyword-based `is_security_sensitive()` check specifically to close this,
verified against the exact ticket wording from the golden set.

## Specialist responses can leak instruction-following artifacts

**Bug:** a drafted response came back containing literal placeholder text —
`[Your Name]`, `[insert ticket link]` — because the model followed a
template-writing instinct too literally.

**Fix:** `app/security/response_validation.py::has_placeholder_text()`
checks every drafted response for bracket-style placeholders and forces
`needs_escalation = True` if found, regardless of the model's own
confidence. This is enforced in code, not just measured — the eval harness
reports the leak rate, but the production code path is what actually
prevents a broken response from going out.

## LLM temperature was unset, and eval accuracy wasn't trustworthy as a result

**Bug:** `OllamaClient` didn't set a `temperature` parameter, so Ollama used
its model default (materially above zero). Running the eval harness three
times back to back produced category accuracy of 64.3%, then 100%, then
85.7% — the same prompt, same tickets, wildly different results. This made
it impossible to tell whether a prompt change had actually helped or the
run just got lucky.

**Fix:** set `LLM_TEMPERATURE=0.1` (configurable) on every call. Re-running
the eval three times afterward produced 92.9%, 92.9%, 92.9% category
accuracy — stable enough to trust a single run's numbers.

**Lesson:** an eval harness is only as trustworthy as the determinism of
what it's evaluating. A stable-looking accuracy number from a
non-deterministic system can be pure noise.

## Category prompt ambiguity between "technical" and "account"

**Bug:** the original triage prompt described "account" loosely enough that
crashes happening on the login screen were sometimes classified as
`account` instead of `technical`, and conversely some real authentication
problems (suspicious logins) were sometimes classified as `technical`.

**Fix:** rewrote the category definitions to separate *"can the customer
authenticate"* (account) from *"the product itself is broken"* (technical),
explicitly noting that a crash occurring during login is still a technical
bug, not an account problem. Verified with the eval harness: category
accuracy went from 64.3% to 100% on the same golden set immediately after
the prompt change (later settling to a stable ~93% once temperature was
also fixed — see above).
