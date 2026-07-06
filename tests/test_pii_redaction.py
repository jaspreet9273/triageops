from app.security.pii_redaction import redact_pii


def test_redacts_email_address() -> None:
    result = redact_pii("Contact me at john.doe@example.com please")
    assert "john.doe@example.com" not in result
    assert "[REDACTED]" in result


def test_redacts_phone_with_dashes() -> None:
    result = redact_pii("My phone is 555-123-4567")
    assert "555-123-4567" not in result
    assert "[REDACTED]" in result


def test_redacts_phone_with_parentheses() -> None:
    result = redact_pii("Call me at (555) 123-4567")
    assert "555" not in result or "[REDACTED]" in result
    assert "(" not in result


def test_redacts_credit_card_number() -> None:
    result = redact_pii("My card number is 4111 1111 1111 1111")
    assert "4111" not in result
    assert "[REDACTED]" in result


def test_leaves_clean_text_unchanged() -> None:
    text = "The app crashes every time I log in"
    assert redact_pii(text) == text


def test_handles_empty_string() -> None:
    assert redact_pii("") == ""


def test_redacts_multiple_pii_instances() -> None:
    result = redact_pii("Email me at a@b.com or call (555) 123-4567")
    assert "a@b.com" not in result
    assert "555" not in result or "(" not in result
    assert result.count("[REDACTED]") == 2
