import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models.ticket import Ticket
from app.services import triage_agent
from eval.dataset import load_golden_dataset
from eval.metrics import build_report, score_ticket
from eval.schemas import EvalReport, GoldenTicket

DEFAULT_REPORT_DIR = Path(__file__).parent / "reports"


def run_evaluation(golden_tickets: list[GoldenTicket]) -> EvalReport:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine)
    db = session_factory()

    results = []

    for golden in golden_tickets:
        ticket = Ticket(customer_id="eval_harness", subject=golden.subject, body=golden.body)
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        try:
            decision = triage_agent.run_triage(db, ticket)
        except RuntimeError as exc:
            print(f"  [{golden.id}] FAILED to get triage decision: {exc}", file=sys.stderr)
            continue

        result = score_ticket(
            golden=golden,
            actual_category=decision.category.value,
            actual_priority=decision.priority.value,
            actual_escalated=decision.escalated,
            actual_confidence=decision.confidence,
            suggested_response=None,
        )
        results.append(result)

        status = "OK" if _ticket_passed(result) else "MISS"
        print(
            f"  [{status}] {golden.id}: category={decision.category.value} "
            f"priority={decision.priority.value} escalated={decision.escalated}"
        )

    db.close()
    return build_report(results)


def _ticket_passed(result) -> bool:
    checks = [result.priority_acceptable]
    if result.category_correct is not None:
        checks.append(result.category_correct)
    if result.escalation_correct is not None:
        checks.append(result.escalation_correct)
    return all(checks)


def print_summary(report: EvalReport) -> None:
    print("\n=== Evaluation Summary ===")
    print(f"Total tickets: {report.total_tickets}")
    if report.category_accuracy is not None:
        print(f"Category accuracy: {report.category_accuracy:.1%}")
    print(f"Priority accuracy: {report.priority_accuracy:.1%}")
    if report.escalation_accuracy is not None:
        print(f"Escalation accuracy: {report.escalation_accuracy:.1%}")
    print(f"Placeholder leak rate: {report.placeholder_leak_rate:.1%}")


def save_report(report: EvalReport, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"eval_report_{timestamp}.json"
    with open(output_path, "w") as f:
        json.dump(report.model_dump(), f, indent=2, default=str)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the triage evaluation harness")
    parser.add_argument(
        "--category-threshold", type=float, default=0.8,
        help="Minimum acceptable category accuracy (default 0.8)",
    )
    parser.add_argument(
        "--priority-threshold", type=float, default=0.8,
        help="Minimum acceptable priority accuracy (default 0.8)",
    )
    parser.add_argument(
        "--escalation-threshold", type=float, default=0.8,
        help="Minimum acceptable escalation accuracy (default 0.8)",
    )
    parser.add_argument(
        "--output-dir", type=Path, default=DEFAULT_REPORT_DIR,
        help="Directory to write the JSON report to",
    )
    args = parser.parse_args()

    golden_tickets = load_golden_dataset()
    print(f"Running evaluation against {len(golden_tickets)} golden tickets...\n")

    report = run_evaluation(golden_tickets)
    print_summary(report)

    report_path = save_report(report, args.output_dir)
    print(f"\nFull report saved to {report_path}")

    failed = False
    if report.category_accuracy is not None and report.category_accuracy < args.category_threshold:
        print(f"FAIL: category accuracy {report.category_accuracy:.1%} below threshold {args.category_threshold:.1%}")
        failed = True
    if report.priority_accuracy < args.priority_threshold:
        print(f"FAIL: priority accuracy {report.priority_accuracy:.1%} below threshold {args.priority_threshold:.1%}")
        failed = True
    if report.escalation_accuracy is not None and report.escalation_accuracy < args.escalation_threshold:
        print(f"FAIL: escalation accuracy {report.escalation_accuracy:.1%} below threshold {args.escalation_threshold:.1%}")
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
