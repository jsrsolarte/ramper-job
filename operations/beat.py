"""Keep Celery's other periodic tasks running when a DB deadline moves."""
from celery.beat import PersistentScheduler

from .schedules import DatabaseRefreshInterval


class RefreshScheduler(PersistentScheduler):
    def tick(self, *args, **kwargs):
        # Celery 5.6 only pops the head when it actually dispatches it.
        # Our next check may be earlier than the real deadline, or the
        # worker may have claimed a cycle since Beat last built the heap.
        # Reorder before deciding which task is due, including in quiet hours.
        if self._heap and isinstance(self._heap[0].entry.schedule, DatabaseRefreshInterval):
            self._heap = None
        return super().tick(*args, **kwargs)
