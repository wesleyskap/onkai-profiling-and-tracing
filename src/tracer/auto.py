import sys
import functools
from typing import Optional
from .collector import EventCollector


def patch_sqlite3(collector: Optional[EventCollector] = None):
    try:
        import sqlite3

        orig_connect = sqlite3.connect

        @functools.wraps(orig_connect)
        def patched_connect(*args, **kwargs):
            conn = orig_connect(*args, **kwargs)
            orig_execute = conn.execute

            @functools.wraps(orig_execute)
            def patched_execute(sql, *exec_args, **exec_kwargs):
                if collector:
                    class DummyCode:
                        co_name = f"auto:sqlite3:{sql[:30]}"
                        co_qualname = f"auto:sqlite3:{sql[:30]}"
                        co_filename = "auto_instrumentation"
                        co_firstlineno = 1

                    collector.push("START", DummyCode(), 0)
                try:
                    return orig_execute(sql, *exec_args, **exec_kwargs)
                finally:
                    if collector:
                        collector.push("RETURN", DummyCode(), 0)

            conn.execute = patched_execute
            return conn

        sqlite3.connect = patched_connect
    except ImportError:
        pass


def auto_instrument(collector: Optional[EventCollector] = None):
    """
    Safely applies zero-code monkey patches to popular libraries.
    """
    patch_sqlite3(collector)
