"""
Local 30-minute scheduler using APScheduler (cron at :00 and :30 IST).
Run: python -m automation.scheduled_jobs
"""
from __future__ import annotations

from apscheduler.schedulers.blocking import BlockingScheduler

import config
from automation.refresh_pipeline import run_refresh_pipeline


def start_scheduler() -> None:
    scheduler = BlockingScheduler(timezone=config.TIMEZONE)
    scheduler.add_job(
        run_refresh_pipeline,
        trigger="cron",
        minute="0,30",
        kwargs={"trigger_type": "scheduled"},
        id="commerce360_30min_refresh",
        replace_existing=True,
    )
    print(f"Commerce360 scheduler started ({config.TIMEZONE}, running at :00 and :30)...")
    scheduler.start()


if __name__ == "__main__":
    start_scheduler()
