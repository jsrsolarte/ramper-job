import os
from copy import deepcopy
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


DEBUG = env_bool("DJANGO_DEBUG", True)
if DEBUG:
    SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "unsafe-local-development-key")
else:
    SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
    if not SECRET_KEY:
        from django.core.exceptions import ImproperlyConfigured

        raise ImproperlyConfigured("DJANGO_SECRET_KEY es obligatorio cuando DJANGO_DEBUG está desactivado")
ALLOWED_HOSTS = [host.strip() for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()]
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

INSTALLED_APPS = [
    "config.apps.PlatformAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "profiles",
    "jobs",
    "matching",
    "dashboard",
    "operations",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "config.middleware.PrivateResponseCacheControlMiddleware",
    "config.middleware.RecordAuthenticatedApplicantActivityMiddleware",
    "config.middleware.LogoutInactiveUsersMiddleware",
    "config.middleware.MandatoryGuidedTourMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "config.context_processors.app_version",
                "config.context_processors.recommendation_notifications",
            ],
        },
    },
]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "ramper_job"),
        "USER": os.getenv("POSTGRES_USER", "ramper_job"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", "ramper_job_local"),
        "HOST": os.getenv("POSTGRES_HOST", "localhost"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": int(os.getenv("POSTGRES_CONN_MAX_AGE", "60")),
    }
}
# Independent connection to the same database so operational telemetry survives
# an enclosing business rollback. Test databases mirror the isolated default.
DATABASES["ai_metrics"] = deepcopy(DATABASES["default"])
DATABASES["ai_metrics"]["TEST"] = {"MIRROR": "default"}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_ROOT = Path(os.getenv("PRIVATE_MEDIA_ROOT", BASE_DIR / "media"))
MEDIA_URL = "/private-media/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "login"
PASSWORD_RESET_TIMEOUT = int(os.getenv("PASSWORD_RESET_TIMEOUT", "259200"))
PUSH_VAPID_PUBLIC_KEY = os.getenv("PUSH_VAPID_PUBLIC_KEY", "").strip()
PUSH_VAPID_PRIVATE_KEY = os.getenv("PUSH_VAPID_PRIVATE_KEY", "").strip()
PUSH_VAPID_SUBJECT = os.getenv("PUSH_VAPID_SUBJECT", "").strip()
PUSH_SUBSCRIPTION_ENCRYPTION_KEY = os.getenv("PUSH_SUBSCRIPTION_ENCRYPTION_KEY", "").strip()

SESSION_COOKIE_SECURE = env_bool("DJANGO_SESSION_COOKIE_SECURE", not DEBUG)
CSRF_COOKIE_SECURE = env_bool("DJANGO_CSRF_COOKIE_SECURE", not DEBUG)
SECURE_SSL_REDIRECT = env_bool("DJANGO_SECURE_SSL_REDIRECT", False)
# Kubernetes health probes reach Gunicorn over HTTP; keep the exception scoped
# to these two public endpoints while normal browser traffic still redirects.
SECURE_REDIRECT_EXEMPT = [r"^healthz$", r"^readyz$"]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

CELERY_BROKER_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULER = "operations.beat:RefreshScheduler"
JOB_REFRESH_MINUTES = int(os.getenv("JOB_REFRESH_MINUTES", "120"))
REFRESH_LOCATION_BATCH_SIZE = min(6, max(1, int(os.getenv("REFRESH_LOCATION_BATCH_SIZE", "6"))))
REFRESH_DETAIL_BATCH_SIZE = min(5, max(1, int(os.getenv("REFRESH_DETAIL_BATCH_SIZE", "5"))))
REFRESH_WORK_LEASE_SECONDS = max(12 * 60, int(os.getenv("REFRESH_WORK_LEASE_SECONDS", "720")))
from operations.schedules import DatabaseRefreshInterval
from celery.schedules import crontab

CELERY_TASK_ROUTES = {
    "operations.quality_watch": {"queue": "matching_v2"},
    "operations.reconcile_account": {"queue": "matching_v2"},
    "operations.recover_reactivations": {"queue": "matching_v2"},
    "dashboard.tasks.discard_stale_recommendations": {"queue": "matching_v2"},
    "dashboard.tasks.archive_inactive_follow_ups": {"queue": "matching_v2"},
    "dashboard.tasks.send_daily_recommendation_summaries": {"queue": "matching_v2"},
    "jobs.tasks.refresh_profile_sources": {"queue": "matching_v2"},
    "jobs.tasks.refresh_sources": {"queue": "matching_v2"},
    "jobs.tasks.refresh_periodic_sources": {"queue": "matching_v2"},
    "operations.tasks.cleanup_operational_history": {"queue": "matching_v2"},
    "operations.tasks.deactivate_inactive_applicants": {"queue": "matching_v2"},
    "matching.tasks.analyze_vacancy_for_profile": {"queue": "matching_v2"},
    "matching.tasks.schedule_legacy_analyses": {"queue": "matching_v2"},
    "matching.tasks.schedule_profile_analyses": {"queue": "matching_v2"},
    "matching.tasks.schedule_vacancy_analysis": {"queue": "matching_v2"},
    "matching.tasks.reconcile_pending_analyses": {"queue": "matching_v2"},
    "matching.tasks.organize_vacancy": {"queue": "matching_v2"},
    "matching.tasks.schedule_eligible_organizations": {"queue": "matching_v2"},
    "matching.tasks.retry_failed_organizations": {"queue": "matching_v2"},
    "matching.tasks.reconcile_organizations": {"queue": "matching_v2"},
}
QUALITY_ENABLED = env_bool("QUALITY_ENABLED", False)
CELERY_BEAT_SCHEDULE = {
    "recover-reactivations": {
        "task": "operations.recover_reactivations", "schedule": 300,
    },
    "quality-watch": {
        "task": "operations.quality_watch", "schedule": crontab(minute="5,15,25,35,45,55"),
    },
    "quality-close": {
        "task": "operations.quality_watch", "schedule": crontab(hour=8, minute=0),
    },
    "discard-stale-recommendations": {
        "task": "dashboard.tasks.discard_stale_recommendations",
        "schedule": crontab(hour=3, minute=0),
    },
    "archive-inactive-follow-ups": {
        "task": "dashboard.tasks.archive_inactive_follow_ups",
        "schedule": crontab(hour=3, minute=30),
    },
    "daily-recommendation-push-summary": {
        "task": "dashboard.tasks.send_daily_recommendation_summaries",
        "schedule": crontab(hour=9, minute=0),
    },
    "refresh-job-sources": {
        "task": "jobs.tasks.refresh_periodic_sources",
        "schedule": DatabaseRefreshInterval(),
    },
    "reprocess-legacy-matching-analyses": {
        "task": "matching.tasks.schedule_legacy_analyses",
        "schedule": int(os.getenv("MATCHING_REPROCESS_SECONDS", "60")),
    },
    "recover-stale-pending-analyses": {
        "task": "matching.tasks.reconcile_pending_analyses",
        "schedule": int(os.getenv("ANALYSIS_RECOVERY_INTERVAL_SECONDS", "60")),
    },
    "recover-stale-vacancy-organizations": {
        "task": "matching.tasks.reconcile_organizations",
        "schedule": 5 * 60,
    },
    "retry-failed-vacancy-organizations": {
        "task": "matching.tasks.retry_failed_organizations",
        "schedule": 15 * 60,
    },
    "cleanup-operational-history": {
        "task": "operations.tasks.cleanup_operational_history",
        "schedule": 24 * 60 * 60,
    },
    "reconcile-refresh-work": {
        "task": "operations.tasks.reconcile_refresh_work",
        "schedule": 5 * 60,
    },
    "deactivate-inactive-applicants": {
        "task": "operations.tasks.deactivate_inactive_applicants",
        "schedule": crontab(hour=3, minute=45),
    },
}
# Redis assigns lower numbers to more urgent work. Fetch only for free slots.
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_WORKER_DISABLE_PREFETCH = True
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 15 * 60
ANALYSIS_RECOVERY_INTERVAL_SECONDS = int(os.getenv("ANALYSIS_RECOVERY_INTERVAL_SECONDS", "60"))
ANALYSIS_RECOVERY_STALE_SECONDS = int(os.getenv("ANALYSIS_RECOVERY_STALE_SECONDS", "300"))
ANALYSIS_RECOVERY_LEASE_SECONDS = int(os.getenv("ANALYSIS_RECOVERY_LEASE_SECONDS", "1200"))
ANALYSIS_RECOVERY_BATCH_SIZE = int(os.getenv("ANALYSIS_RECOVERY_BATCH_SIZE", "50"))

ELEMPLEO_SEARCH_URL = os.getenv("ELEMPLEO_SEARCH_URL", "https://www.elempleo.com/co/ofertas-empleo")
COMPUTRABAJO_USER_AGENT = os.getenv(
    "COMPUTRABAJO_USER_AGENT",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36",
)
MAGNETO_USER_AGENT = os.getenv("MAGNETO_USER_AGENT", "RamperJob (public vacancy search)")
OMNIROUTE_BASE_URL = os.getenv("OMNIROUTE_BASE_URL", "")
OMNIROUTE_API_KEY = os.getenv("OMNIROUTE_API_KEY", "")
OMNIROUTE_MODEL = os.getenv("OMNIROUTE_MODEL", "")
OMNIROUTE_TIMEOUT_SECONDS = int(os.getenv("OMNIROUTE_TIMEOUT_SECONDS", "180"))
OMNIROUTE_CHAT_COMPLETIONS_PATH = os.getenv("OMNIROUTE_CHAT_COMPLETIONS_PATH") or "chat/completions"

# Shared across workers and web processes when a gateway and Redis are configured.
OMNIROUTE_PRIMARY_SCORE_TIMEOUT = max(1, min(
    OMNIROUTE_TIMEOUT_SECONDS, int(os.getenv("OMNIROUTE_PRIMARY_SCORE_TIMEOUT", "25")),
))
OMNIROUTE_GUARDS = bool(OMNIROUTE_BASE_URL and os.getenv("REDIS_URL"))
OMNIROUTE_CONCURRENCY = max(1, int(os.getenv("OMNIROUTE_CONCURRENCY", "2")))
OMNIROUTE_ROUTES = {
    stage: tuple(dict.fromkeys(m.strip() for m in os.getenv(
        f"OMNIROUTE_{stage.upper()}_MODELS", ""
    ).split(",") if m.strip()))
    for stage in ("profile_evidence", "scoring", "organization", "keywords", "title_preselection")
}
# Opt-in only. Aliases such as auto may themselves include the reserve provider.
OMNIROUTE_PRIMARY_POOL = tuple(dict.fromkeys(
    route.strip() for route in os.getenv("OMNIROUTE_PRIMARY_POOL", "").split(",") if route.strip()
))
OMNIROUTE_BACKUP_MODEL = os.getenv("OMNIROUTE_BACKUP_MODEL", "").strip()
