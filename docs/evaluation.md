# Evaluation methodology

## Why a golden dataset instead of spot-checking with curl

Manually testing a handful of tickets tells you whether the system works on
the tickets you happened to think of. It doesn't tell you whether a prompt
change made things better or worse overall, and it doesn't catch
regressions when you touch a prompt for an unrelated reason. The golden
dataset (`eval/golden/triage_golden_set.json`) exists to make "did this
change help" an answerable, repeatable question instead of a vibe.

## Dataset design

15 tickets, each with:

- `expected_category` — the category a reasonable human triager would
  assign. Set to `null` for the one ticket (`vague_ambiguous_ticket`) whose
  entire point is that it's too vague to classify confidently; grading its
  category would be grading noise.
- `acceptable_priorities` — a *list*, not a single value. Reasonable people
  can disagree on medium vs. high for a given ticket; the list captures
  that tolerance instead of forcing a single "correct" answer that isn't
  actually unambiguous.
- `expected_escalation` — `true`, `false`, or `null` (don't grade). Only set
  where escalation is genuinely unambiguous: a multi-day outage should
  obviously escalate, a routine feature question obviously shouldn't. Left
  `null` on tickets where reasonable judgment could go either way.

The set intentionally includes tickets designed to be hard: a login-crash
that shouldn't be confused with an account/access issue, a security
incident that should escalate regardless of confidence, and one ticket with
almost no content at all.

## Metrics

- **Category accuracy** — exact match against `expected_category`, only
  over tickets where it's set.
- **Priority accuracy** — is the actual priority in `acceptable_priorities`.
- **Escalation accuracy** — exact match against `expected_escalation`, only
  over tickets where it's set.
- **Placeholder leak rate** — fraction of drafted responses containing
  bracket-style placeholder text (`[Your Name]` and similar). This should
  be 0% given the runtime fix in `app/security/response_validation.py`; a
  non-zero rate here would mean that fix has regressed.

## Running it

```bash
python -m eval.run_eval
```

Runs the real triage (and specialist, where reached) pipeline against your
configured Ollama model, using an isolated in-memory SQLite database so it
never touches production data. Prints a per-ticket OK/MISS line, a summary,
and saves a timestamped JSON report to `eval/reports/`.

Exits non-zero if any metric falls below its threshold
(`--category-threshold`, `--priority-threshold`, `--escalation-threshold`,
each defaulting to 0.8), so it can gate a CI pipeline if wired in.

## Non-determinism: read this before trusting a single run

Local LLMs are not deterministic by default. `LLM_TEMPERATURE` (default
`0.1`) controls this — low temperature substantially reduces run-to-run
variance for classification-style tasks, but does not guarantee bit-exact
reproducibility on every backend. If you see meaningfully different
accuracy numbers across consecutive runs with no code change in between,
that is itself a signal worth paying attention to, not just noise to
average away — run it 3+ times before concluding a change helped or hurt.

## Known, currently-unfixed findings

These are real, reproducible results as of the last evaluation run, kept
here deliberately rather than hidden:

- **`account_deletion_request` is reliably classified as `general` instead
  of `account`.** Suspected cause: the account category's framing question
  ("is this about whether the customer CAN authenticate") doesn't naturally
  apply to a deletion request, even though deletion is listed as an account
  example in the same prompt. The framing likely undercuts the example.
- **`tech_outage_critical` reliably comes back `priority: high`, not
  `critical`.** Once temperature was fixed, this stopped being noise and
  became a consistent result — worth either adding explicit criteria for
  what counts as `critical` in the prompt, or reconsidering whether the
  golden label is stricter than is reasonable to expect.
- **Genuinely vague tickets don't reliably trigger the low-confidence
  escalation path.** The model tends to be more confident than the
  available information warrants; a keyword-based rule can't help here
  since there's no specific signal to match against. This would need
  either a stricter confidence threshold or a dedicated
  "is this ticket too vague to classify" check upstream of triage.

## Extending the dataset

Add entries to `eval/golden/triage_golden_set.json` following the existing
shape. Favor tickets that are hard in a specific, nameable way (ambiguous
category boundary, edge-case priority, a phrase that might trigger a false
positive in the injection or escalation heuristics) over tickets that are
easy and merely pad the count.
