from datetime import timedelta

from celery.schedules import schedule, schedstate
from django.conf import settings
from django.db import DatabaseError


class DatabaseRefreshInterval(schedule):
    """Allow Beat to pick up the persisted interval while it runs."""

    def __init__(self, run_every=None, relative=False, nowfun=None, app=None):
        run_every = run_every or timedelta(minutes=settings.JOB_REFRESH_MINUTES)
        super().__init__(run_every=run_every, relative=relative, nowfun=nowfun, app=app)

    def is_due(self, last_run_at):
        from .parameters import current_refresh_interval_minutes
        from .scheduling import next_periodic_refresh_schedule

        now = self.now()
        try:
            self.run_every = timedelta(minutes=current_refresh_interval_minutes())
        except DatabaseError:
            return schedstate(False, 30)
        plan = next_periodic_refresh_schedule(now=now, initial_anchor=last_run_at, interval=self.run_every)
        if plan["status"] != "scheduled" or plan.get("quiet_window"):
            return schedstate(False, 30)
        due = plan["next_at"]
        remaining = (due - now).total_seconds()
        if remaining > 0:
            return schedstate(False, min(60, remaining))
        # Beat may have just dispatched or restarted while the worker is busy.
        # The worker still atomically claims the persisted cycle.
        since_dispatch = (now - last_run_at).total_seconds()
        if last_run_at >= due and 0 <= since_dispatch < 60:
            return schedstate(False, 60 - since_dispatch)
        return schedstate(True, 60)
