from eval.metrics import build_report, has_placeholder_text, score_ticket
from eval.schemas import GoldenTicket


def make_golden(
    expected_category: str | None = "technical",
    acceptable_priorities: list[str] | None = None,
    expected_escalation: bool | None = None,
) -> GoldenTicket:
    return GoldenTicket(
        id="test_ticket",
        subject="Test subject",
        body="Test body",
        expected_category=expected_category,
        acceptable_priorities=acceptable_priorities or ["low", "medium"],
        expected_escalation=expected_escalation,
    )


def test_has_placeholder_text_detects_brackets() -> None:
    assert has_placeholder_text("Please contact [Your Name] for help") is True
    assert has_placeholder_text("This is a normal response") is False
    assert has_placeholder_text("List [item without closing") is False


def test_score_ticket_marks_correct_category_and_priority() -> None:
    golden = make_golden(expected_category="technical", acceptable_priorities=["high"])

    result = score_ticket(
        golden=golden,
        actual_category="technical",
        actual_priority="high",
        actual_escalated=False,
        actual_confidence=0.9,
        suggested_response="Please try restarting the app.",
    )

    assert result.category_correct is True
    assert result.priority_acceptable is True
    assert result.response_has_placeholder is False


def test_score_ticket_marks_incorrect_category() -> None:
    golden = make_golden(expected_category="technical", acceptable_priorities=["high"])

    result = score_ticket(
        golden=golden,
        actual_category="billing",
        actual_priority="high",
        actual_escalated=False,
        actual_confidence=0.9,
        suggested_response=None,
    )

    assert result.category_correct is False


def test_score_ticket_skips_category_grading_when_expected_is_none() -> None:
    golden = make_golden(expected_category=None, acceptable_priorities=["low", "medium", "high"])

    result = score_ticket(
        golden=golden,
        actual_category="general",
        actual_priority="medium",
        actual_escalated=True,
        actual_confidence=0.4,
        suggested_response=None,
    )

    assert result.category_correct is None


def test_score_ticket_checks_escalation_when_expected() -> None:
    golden = make_golden(expected_escalation=True, acceptable_priorities=["critical"])

    correct = score_ticket(
        golden=golden,
        actual_category="technical",
        actual_priority="critical",
        actual_escalated=True,
        actual_confidence=0.9,
        suggested_response=None,
    )
    incorrect = score_ticket(
        golden=golden,
        actual_category="technical",
        actual_priority="critical",
        actual_escalated=False,
        actual_confidence=0.9,
        suggested_response=None,
    )

    assert correct.escalation_correct is True
    assert incorrect.escalation_correct is False


def test_score_ticket_detects_placeholder_in_response() -> None:
    golden = make_golden()

    result = score_ticket(
        golden=golden,
        actual_category="technical",
        actual_priority="low",
        actual_escalated=False,
        actual_confidence=0.8,
        suggested_response="Best regards, [Your Name]",
    )

    assert result.response_has_placeholder is True


def test_build_report_aggregates_accuracy_correctly() -> None:
    golden_all_correct = make_golden(expected_category="technical", acceptable_priorities=["high"])
    golden_wrong_category = make_golden(expected_category="billing", acceptable_priorities=["high"])

    results = [
        score_ticket(
            golden=golden_all_correct,
            actual_category="technical",
            actual_priority="high",
            actual_escalated=False,
            actual_confidence=0.9,
            suggested_response=None,
        ),
        score_ticket(
            golden=golden_wrong_category,
            actual_category="technical",
            actual_priority="high",
            actual_escalated=False,
            actual_confidence=0.9,
            suggested_response=None,
        ),
    ]

    report = build_report(results)

    assert report.total_tickets == 2
    assert report.category_accuracy == 0.5
    assert report.priority_accuracy == 1.0


def test_build_report_handles_no_graded_category_entries() -> None:
    golden = make_golden(expected_category=None, acceptable_priorities=["low"])

    results = [
        score_ticket(
            golden=golden,
            actual_category="general",
            actual_priority="low",
            actual_escalated=False,
            actual_confidence=0.9,
            suggested_response=None,
        )
    ]

    report = build_report(results)

    assert report.category_accuracy is None
    assert report.priority_accuracy == 1.0
