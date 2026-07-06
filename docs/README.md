# Documentation

- [`architecture.md`](./architecture.md) — system overview, component
  diagram, data model, and why the orchestration is a hand-rolled state
  machine instead of a framework
- [`decisions.md`](./decisions.md) — a running log of non-obvious
  engineering decisions and the real bugs that led to some of them, in the
  order they came up
- [`evaluation.md`](./evaluation.md) — golden dataset design, metrics,
  how to run and extend the eval harness, and currently known,
  unfixed accuracy gaps
- [`security-and-observability.md`](./security-and-observability.md) —
  prompt injection defense, PII redaction, structured logging, and tracing

Start with `architecture.md` for a first read. `decisions.md` is the most
useful one for understanding *why* things are built the way they are,
including the mistakes that shaped some of the final design.
