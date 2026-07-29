import sys
import time
from typing import Callable, Optional, Set, List

try:
    from . import fast_core
    C_EXTENSION_AVAILABLE = True
except ImportError:
    C_EXTENSION_AVAILABLE = False


class MonitoringEngine:
    """
    Low-level interface with sys.monitoring (PEP 669).
    Manages tool_id allocation, callbacks, and module filtering.
    """

    def __init__(
        self,
        tool_id: int = sys.monitoring.PROFILER_ID,
        include_modules: Optional[List[str]] = None,
        exclude_modules: Optional[List[str]] = None,
        use_c_extension: bool = True,
    ):
        self.tool_id = tool_id
        self.is_active = False
        self.use_c_extension = use_c_extension and C_EXTENSION_AVAILABLE
        self._on_start_cb: Optional[Callable] = None
        self._on_return_cb: Optional[Callable] = None
        self._on_unwind_cb: Optional[Callable] = None
        self._on_raise_cb: Optional[Callable] = None

        self.include_modules: Set[str] = set(include_modules) if include_modules else set()
        self.exclude_modules: Set[str] = {
            "tracer",
            "sys",
            "monitoring",
            "importlib",
            "pytest",
            "_pytest",
            "unittest",
        }
        if exclude_modules:
            self.exclude_modules.update(exclude_modules)

    def register_callbacks(
        self,
        on_start: Optional[Callable] = None,
        on_return: Optional[Callable] = None,
        on_unwind: Optional[Callable] = None,
        on_raise: Optional[Callable] = None,
    ) -> None:
        self._on_start_cb = on_start
        self._on_return_cb = on_return
        self._on_unwind_cb = on_unwind
        self._on_raise_cb = on_raise

    def start(self) -> None:
        if self.is_active:
            return

        sys.monitoring.use_tool_id(self.tool_id, "onkai_tracer")

        events = 0

        if self._on_start_cb:
            handler = fast_core.fast_start if self.use_c_extension else self._py_start_handler
            sys.monitoring.register_callback(self.tool_id, sys.monitoring.events.PY_START, handler)
            events |= sys.monitoring.events.PY_START

        if self._on_return_cb:
            handler = fast_core.fast_return if self.use_c_extension else self._py_return_handler
            sys.monitoring.register_callback(self.tool_id, sys.monitoring.events.PY_RETURN, handler)
            events |= sys.monitoring.events.PY_RETURN

        if self._on_unwind_cb:
            sys.monitoring.register_callback(
                self.tool_id, sys.monitoring.events.PY_UNWIND, self._py_unwind_handler
            )
            events |= sys.monitoring.events.PY_UNWIND

        if self._on_raise_cb:
            sys.monitoring.register_callback(
                self.tool_id, sys.monitoring.events.RAISE, self._py_raise_handler
            )
            events |= sys.monitoring.events.RAISE

        sys.monitoring.set_events(self.tool_id, events)
        self.is_active = True

    def stop(self) -> None:
        if not self.is_active:
            return

        sys.monitoring.set_events(self.tool_id, 0)
        for event in (
            sys.monitoring.events.PY_START,
            sys.monitoring.events.PY_RETURN,
            sys.monitoring.events.PY_UNWIND,
            sys.monitoring.events.RAISE,
        ):
            sys.monitoring.register_callback(self.tool_id, event, None)
        sys.monitoring.free_tool_id(self.tool_id)
        self.is_active = False

    def _should_ignore(self, code_obj) -> bool:
        mod_name = code_obj.co_filename

        if self.include_modules:
            matched = any(inc in mod_name for inc in self.include_modules)
            if not matched:
                return True

        for exc in self.exclude_modules:
            if exc in mod_name and "test_tracer.py" not in mod_name:
                return True

        return False

    def _py_start_handler(self, code_obj, instruction_offset):
        if self._should_ignore(code_obj):
            return
        timestamp = time.perf_counter_ns()
        if self._on_start_cb:
            self._on_start_cb(code_obj, instruction_offset, timestamp)

    def _py_return_handler(self, code_obj, instruction_offset, retval):
        if self._should_ignore(code_obj):
            return
        timestamp = time.perf_counter_ns()
        if self._on_return_cb:
            self._on_return_cb(code_obj, instruction_offset, retval, timestamp)

    def _py_unwind_handler(self, code_obj, instruction_offset, exception):
        if self._should_ignore(code_obj):
            return
        timestamp = time.perf_counter_ns()
        if self._on_unwind_cb:
            self._on_unwind_cb(code_obj, instruction_offset, exception, timestamp)

    def _py_raise_handler(self, code_obj, instruction_offset, exception):
        if self._should_ignore(code_obj):
            return
        timestamp = time.perf_counter_ns()
        if self._on_raise_cb:
            self._on_raise_cb(code_obj, instruction_offset, exception, timestamp)
