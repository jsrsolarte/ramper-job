"""Per-delivery timings. Never collect request or response content."""
from contextvars import ContextVar
from functools import wraps
from time import perf_counter

_current = ContextVar("matching_delivery", default=None)


def measured_delivery(task):
    @wraps(task)
    def run(*args, **kwargs):
        token = _current.set({})
        try:
            return task(*args, **kwargs)
        finally:
            _current.reset(token)
    return run


def claim(item, stage):
    state = _current.get()
    if state is None:
        return
    queued = item.last_enqueued_at or item.created_at
    state.update(stage=stage, start=perf_counter(),
                 queue_ms=max(0, round((item.processing_started_at - queued).total_seconds() * 1000)),
                 primary_ms=0, backup_ms=0)


def observe(stage, kind, operation_id, duration_ms):
    state = _current.get()
    if state and stage == state["stage"]:
        state["operation_id"] = str(operation_id)
        state["backup_ms" if kind == "backup" else "primary_ms"] += duration_ms


def snapshot(stage):
    state = _current.get()
    if state and state["stage"] == stage:
        data = state.copy()
        data["processing_ms"] = max(0, round((perf_counter() - data.pop("start")) * 1000))
        return data
    return None
