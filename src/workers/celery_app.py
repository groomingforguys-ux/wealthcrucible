"""
Celery Application Configuration
================================
Async task queue for background SaptAlpha pipeline operations.
Redis is the broker and result backend.

Workers:
  - account_worker:     ClientAccount creation, welcome flow
  - kyc_worker:         CVL-KRA / NDML CKYC HTTP calls
  - aa_worker:          Account Aggregator consent polling
  - compliance_worker:  SHA-256 vault, IAASB export
  - execution_worker:   Broker gateway routing, fill reconciliation
  - settlement_worker:  T+1 settlement updates
  - alert_worker:       WhatsApp/push notifications
  - scheduler_worker:   Drift checks, rebalance triggers
"""

from __future__ import annotations

try:
    from celery import Celery
    HAS_CELERY = True
except ImportError:
    HAS_CELERY = False
    Celery = None  # type: ignore

from src.config import get_settings

settings = get_settings()

redis_url = getattr(settings, "redis_url", "redis://localhost:6379/1")

if HAS_CELERY and Celery is not None:
    app = Celery(
        "saptalpha",
        broker=redis_url,
        backend=redis_url,
        include=[
            "src.workers.account_worker",
            "src.workers.kyc_worker",
            "src.workers.aa_worker",
            "src.workers.aa_reconciliation_worker",
            "src.workers.compliance_worker",
            "src.workers.execution_worker",
            "src.workers.settlement_worker",
            "src.workers.alert_worker",
            "src.workers.scheduler_worker",
        ],
    )

    celery_conf = {
        "task_serializer": "json",
        "accept_content": ["json"],
        "result_serializer": "json",
        "timezone": "Asia/Kolkata",
        "enable_utc": False,
        "task_track_started": True,
        "task_acks_late": True,
        "task_reject_on_worker_lost": True,
        "broker_connection_retry_on_startup": True,
        "task_default_retry_delay": 60,
        "task_max_retries": 3,
        "result_expires": 3600,
        "worker_prefetch_multiplier": 1,
        "broker_transport_options": {"visibility_timeout": 3600},
    }
    try:
        from celery.schedules import crontab
        celery_conf["beat_schedule"] = {
            "nightly-aa-reconciliation": {
                "task": "nightly_aa_reconciliation",
                "schedule": crontab(hour=23, minute=30),
            },
            "daily-drift-scan": {
                "task": "daily_drift_scan",
                "schedule": crontab(hour=15, minute=35),
            },
            "daily-bhavcopy-refresh": {
                "task": "daily_bhavcopy_refresh",
                "schedule": crontab(hour=18, minute=30),
            },
            "expire-stale-deeplinks": {
                "task": "expire_stale_deep_links",
                "schedule": crontab(hour=0, minute=15),
            },
        }
    except Exception:
        pass
    app.conf.update(**celery_conf)
else:
    class _MockCeleryApp:
        def task(self, *args, **kwargs):
            def decorator(fn):
                fn.delay = fn
                fn.apply_async = lambda args=None, kwargs=None, **kw: fn(*(args or ()), **(kwargs or {}))
                return fn
            return decorator

    app = _MockCeleryApp()

KYC_QUEUE = "kyc"
AA_QUEUE = "aa"
COMPLIANCE_QUEUE = "compliance"
EXECUTION_QUEUE = "execution"
SETTLEMENT_QUEUE = "settlement"
ALERT_QUEUE = "alert"
ACCOUNT_QUEUE = "account"
SCHEDULER_QUEUE = "scheduler"


def get_celery_app() -> Celery:
    return app
