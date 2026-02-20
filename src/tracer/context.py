import contextvars
from dataclasses import dataclass
from typing import Optional

# Context variable to hold current trace/span context across coroutines and threads
current_trace_id: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "current_trace_id", default=None
)


def get_current_trace_id() -> Optional[str]:
    return current_trace_id.get()


def set_current_trace_id(trace_id: str) -> None:
    current_trace_id.set(trace_id)
