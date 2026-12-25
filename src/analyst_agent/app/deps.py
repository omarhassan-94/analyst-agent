"""Run-time state shared by the analyst's tools for one conversation turn."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

MAX_QUERIES = 6


@dataclass
class Deps:
    domain: Optional[str]
    emit: Callable[[dict], None] = lambda ev: None            # live events for the UI and the run log
    approve: Optional[Callable[[dict], Optional[str]]] = None  # blocking: shows the plan, returns "approve" or the user's change
    ask: Optional[Callable[[str], Optional[str]]] = None       # blocking: asks the user one question
    max_retries: int = 2
    results: dict = field(default_factory=dict)               # r1, r2, ... tables available to run_python
    queries: int = 0
    events: list = field(default_factory=list)                # everything emitted, kept for the log
    plan_approved: bool = False
    started: float = field(default_factory=time.time)
    extra: dict = field(default_factory=dict)

    def send(self, **ev: Any):
        ev["t"] = round(time.time() - self.started, 2)
        self.events.append(ev)
        self.emit(ev)
