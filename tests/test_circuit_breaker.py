import time

import pytest

from app.services.circuit_breaker import CircuitBreaker, CircuitOpenError, CircuitState


def test_circuit_opens_after_failure_threshold() -> None:
    breaker = CircuitBreaker(failure_threshold=3, recovery_timeout_seconds=60.0)

    def failing_call() -> None:
        raise ValueError("boom")

    for _ in range(3):
        with pytest.raises(ValueError):
            breaker.call(failing_call)

    assert breaker.state == CircuitState.OPEN

    with pytest.raises(CircuitOpenError):
        breaker.call(failing_call)


def test_circuit_recovers_to_half_open_then_closes_on_success() -> None:
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=0.05)

    def failing_call() -> None:
        raise ValueError("boom")

    with pytest.raises(ValueError):
        breaker.call(failing_call)

    assert breaker.state == CircuitState.OPEN

    time.sleep(0.1)

    assert breaker.state == CircuitState.HALF_OPEN

    result = breaker.call(lambda: "ok")

    assert result == "ok"
    assert breaker.state == CircuitState.CLOSED


def test_circuit_reopens_on_half_open_failure() -> None:
    breaker = CircuitBreaker(failure_threshold=1, recovery_timeout_seconds=0.05)

    def failing_call() -> None:
        raise ValueError("boom")

    with pytest.raises(ValueError):
        breaker.call(failing_call)

    time.sleep(0.1)
    assert breaker.state == CircuitState.HALF_OPEN

    with pytest.raises(ValueError):
        breaker.call(failing_call)

    assert breaker.state == CircuitState.OPEN
