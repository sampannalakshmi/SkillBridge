"""Daily Job Synchronization Service.
- Thread-safe overlap protection so concurrent cron/manual/startup syncs never collide.
- Preserves existing vacancies if a provider fails and logs detailed error entries.
- Idempotent upsert + verification grace period before closing missing vacancies.
"""

import asyncio
import threading
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.config import settings
from app.database import utc_now_iso
from app.db_repo import repo
from app.services.job_providers import get_registered_providers

_SYNC_LOCK = threading.Lock()
_DAILY_TASK: Optional[asyncio.Task] = None


def run_job_sync(trigger_type: str = "manual") -> Dict[str, Any]:
    """Executes one full synchronization pass across all registered job providers."""
    if not _SYNC_LOCK.acquire(blocking=False):
        return {
            "status": "skipped_overlap",
            "message": "A job synchronization run is already in progress.",
        }

    started_at = utc_now_iso()
    providers = get_registered_providers()
    providers_attempted: List[str] = []
    error_logs: List[Dict[str, str]] = []
    jobs_fetched = 0
    jobs_inserted = 0
    jobs_updated = 0
    jobs_pending = 0

    try:
        for provider in providers:
            if not provider.is_configured():
                error_logs.append(
                    {
                        "provider": provider.name,
                        "level": "info",
                        "message": "Provider skipped: authorization credentials not configured.",
                    }
                )
                continue

            providers_attempted.append(provider.name)
            try:
                normalized_jobs = provider.fetch_jobs()
                jobs_fetched += len(normalized_jobs)
                seen_ids = []
                for job in normalized_jobs:
                    seen_ids.append(job["provider_job_id"])
                    action = repo.upsert_synced_opportunity(job)
                    if action == "inserted":
                        jobs_inserted += 1
                    else:
                        jobs_updated += 1

                # Only reconcile missing jobs when provider returned a valid non-empty response
                if normalized_jobs:
                    jobs_pending += repo.reconcile_missing_provider_jobs(provider.name, seen_ids)
            except Exception as exc:
                # Preserve previously fetched jobs on provider failure
                error_logs.append(
                    {
                        "provider": provider.name,
                        "level": "error",
                        "message": f"Provider sync failed (existing records preserved): {exc}",
                    }
                )

        has_errors = any(e["level"] == "error" for e in error_logs)
        if not providers_attempted:
            overall_status = "failed"
        elif has_errors and (jobs_inserted + jobs_updated) > 0:
            overall_status = "partial"
        elif has_errors:
            overall_status = "failed"
        else:
            overall_status = "success"

        completed_at = utc_now_iso()
        log_entry = repo.create_job_sync_log(
            {
                "trigger_type": trigger_type,
                "status": overall_status,
                "providers_attempted": providers_attempted,
                "jobs_fetched": jobs_fetched,
                "jobs_inserted": jobs_inserted,
                "jobs_updated": jobs_updated,
                "jobs_pending": jobs_pending,
                "error_logs": error_logs,
                "started_at": started_at,
                "completed_at": completed_at,
            }
        )
        return {
            "status": overall_status,
            "sync_log": log_entry,
            "provider_statuses": [p.status_info() for p in providers],
        }
    finally:
        _SYNC_LOCK.release()


def _should_run_daily_sync() -> bool:
    logs = repo.list_job_sync_logs(limit=1)
    if not logs:
        return True
    last_ts = logs[0].get("completed_at") or logs[0].get("started_at")
    if not last_ts:
        return True
    try:
        dt = datetime.fromisoformat(last_ts.replace("Z", "+00:00"))
        return (datetime.now(timezone.utc) - dt) >= timedelta(hours=23)
    except Exception:
        return True


async def _daily_sync_worker() -> None:
    while True:
        try:
            if _should_run_daily_sync():
                await asyncio.to_thread(run_job_sync, "scheduled")
        except Exception:
            pass
        # Check every 6 hours; only executes once per ~24h window
        await asyncio.sleep(6 * 3600)


def start_daily_scheduler() -> None:
    global _DAILY_TASK
    if settings.ENABLE_DAILY_JOB_SYNC and _DAILY_TASK is None:
        _DAILY_TASK = asyncio.create_task(_daily_sync_worker())


def stop_daily_scheduler() -> None:
    global _DAILY_TASK
    if _DAILY_TASK is not None:
        _DAILY_TASK.cancel()
        _DAILY_TASK = None
