from unittest.mock import Mock

import pytest

from ai_sprint_core.errors import PermanentLLMError, TransientLLMError
from invoice_extractor.throttle import ThrottledLLM


class FakeClock:
    """A clock that only moves when the code under test sleeps."""

    def __init__(self):
        self.now = 0.0
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def throttled(llm, clock, **kw):
    return ThrottledLLM(llm, min_interval=6.5, base_delay=5.0, sleep=clock.sleep, clock=clock.time, **kw)


def test_first_call_does_not_wait():
    clock = FakeClock()
    throttled(Mock(return_value="ok"), clock)("p")
    assert clock.sleeps == []


def test_back_to_back_calls_are_spaced_out():
    clock = FakeClock()
    llm = throttled(Mock(return_value="ok"), clock)
    llm("a")
    llm("b")
    assert clock.sleeps == [6.5]


def test_transient_error_is_retried_then_succeeds():
    clock = FakeClock()
    inner = Mock(side_effect=[TransientLLMError("429"), "ok"])
    assert throttled(inner, clock)("p") == "ok"
    assert inner.call_count == 2


def test_gives_up_after_retries():
    clock = FakeClock()
    inner = Mock(side_effect=TransientLLMError("429"))
    with pytest.raises(TransientLLMError):
        throttled(inner, clock, retries=2)("p")
    assert inner.call_count == 3


def test_permanent_error_is_not_retried():
    clock = FakeClock()
    inner = Mock(side_effect=PermanentLLMError("401"))
    with pytest.raises(PermanentLLMError):
        throttled(inner, clock)("p")
    assert inner.call_count == 1
