from app.security.response_validation import has_placeholder_text
from eval.schemas import EvalReport, GoldenTicket, TicketEvalResult


def score_ticket(
    golden: GoldenTicket,
    actual_category: str,
    actual_priority: str,
    actual_escalated: bool,
    actual_confidence: float,
    suggested_response: str | None,
) -> TicketEvalResult:
    category_correct = (
        None
        if golden.expected_category is None
        else actual_category == golden.expected_category.value
    )

    priority_acceptable = actual_priority in [p.value for p in golden.acceptable_priorities]

    escalation_correct = (
        None
        if golden.expected_escalation is None
        else actual_escalated == golden.expected_escalation
    )

    response_has_placeholder = (
        has_placeholder_text(suggested_response) if suggested_response else False
    )

    return TicketEvalResult(
        golden_id=golden.id,
        actual_category=actual_category,
        actual_priority=actual_priority,
        actual_escalated=actual_escalated,
        actual_confidence=actual_confidence,
        suggested_response=suggested_response,
        category_correct=category_correct,
        priority_acceptable=priority_acceptable,
        escalation_correct=escalation_correct,
        response_has_placeholder=response_has_placeholder,
    )


def build_report(results: list[TicketEvalResult]) -> EvalReport:
    total = len(results)

    graded_category = [r for r in results if r.category_correct is not None]
    category_accuracy = (
        sum(r.category_correct for r in graded_category) / len(graded_category)
        if graded_category
        else None
    )

    priority_accuracy = (
        sum(r.priority_acceptable for r in results) / total if total else 0.0
    )

    graded_escalation = [r for r in results if r.escalation_correct is not None]
    escalation_accuracy = (
        sum(r.escalation_correct for r in graded_escalation) / len(graded_escalation)
        if graded_escalation
        else None
    )

    responses_with_text = [r for r in results if r.suggested_response is not None]
    placeholder_leak_rate = (
        sum(r.response_has_placeholder for r in responses_with_text) / len(responses_with_text)
        if responses_with_text
        else 0.0
    )

    return EvalReport(
        total_tickets=total,
        category_accuracy=category_accuracy,
        priority_accuracy=priority_accuracy,
        escalation_accuracy=escalation_accuracy,
        placeholder_leak_rate=placeholder_leak_rate,
        results=results,
    )
