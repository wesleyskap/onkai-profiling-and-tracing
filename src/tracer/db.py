import functools
import time
from typing import Callable, Any, Optional
from .collector import EventCollector
from .context import get_current_trace_id


def trace_db_query(collector: Optional[EventCollector] = None):
    """
    Decorator to manually instrument database queries or custom data access methods.
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            start_ns = time.perf_counter_ns()
            has_error = False
            try:
                return func(*args, **kwargs)
            except Exception as exc:
                has_error = True
                raise exc
            finally:
                end_ns = time.perf_counter_ns()
                if collector:
                    class DummyCode:
                        co_name = f"db_query:{func.__name__}"
                        co_qualname = f"db_query:{func.__name__}"
                        co_filename = "db_instrumentation"
                        co_firstlineno = 1

                    collector.push("START", DummyCode(), start_ns)
                    event_type = "UNWIND" if has_error else "RETURN"
                    collector.push(event_type, DummyCode(), end_ns)

        return wrapper

    return decorator
