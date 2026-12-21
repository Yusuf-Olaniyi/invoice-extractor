import threading
import time
from typing import Callable

from ai_sprint_core.errors import TransientLLMError


class ThrottledLLM:
    """Wraps an LLM function: spaces calls out to respect a rate limit, and retries transient errors.

    FastAPI runs plain `def` endpoints on several threads, so the spacing is
    protected by a lock: two requests can't both decide it's their turn.
    """

    def __init__(
        self,
        llm: Callable[[str], str],
        min_interval: float = 6.5,
        retries: int = 3,
        base_delay: float = 5.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.llm = llm
        self.min_interval = min_interval
        self.retries = retries
        self.base_delay = base_delay
        self.sleep = sleep
        self.clock = clock
        self._lock = threading.Lock()
        self._last_call = float("-inf")

    def _wait_for_turn(self) -> None:
        with self._lock:
            wait = self.min_interval - (self.clock() - self._last_call)
            if wait > 0:
                self.sleep(wait)
            self._last_call = self.clock()

    def __call__(self, prompt: str) -> str:
        for attempt in range(self.retries + 1):
            self._wait_for_turn()
            try:
                return self.llm(prompt)
            except TransientLLMError:
                if attempt == self.retries:
                    raise
                self.sleep(self.base_delay * 2**attempt)
        raise AssertionError("unreachable")
