"""Coordinate OmniRoute traffic across processes using the app's Redis."""
import logging
import random
from contextlib import contextmanager
from email.utils import parsedate_to_datetime
from functools import lru_cache
from hashlib import sha256
from math import ceil
from time import time

from django.conf import settings
from redis import Redis, RedisError

logger = logging.getLogger(__name__)


class OmniRouteError(Exception):
    """The configured model gateway could not return a usable response."""

    def __init__(self, message, *, category="omniroute.error", repair_duration_ms=0,
                 repair_input_tokens=None, repair_output_tokens=None, call_duration_ms=0,
                 input_tokens=None, output_tokens=None, repair_attempted=False,
                 format_action="direct", retry_after=0):
        super().__init__(message)
        self.category = category
        self.exhausted = False
        self.retry_after = retry_after
        self.repair_duration_ms = repair_duration_ms
        self.repair_input_tokens = repair_input_tokens
        self.repair_output_tokens = repair_output_tokens
        self.call_duration_ms = call_duration_ms
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.repair_attempted = repair_attempted
        self.format_action = format_action


PAUSES = {
    "omniroute.http_429": 120,
    "omniroute.http_502": 30,
    "omniroute.http_503": 60,
    "omniroute.http_504": 60,
    "omniroute.timeout": 45,
    "omniroute.connection": 30,
    "omniroute.model_unsupported": 900,
}


def retry_after(value):
    if not isinstance(value, str):
        return 0
    try:
        seconds = int(value) if value.isdecimal() else ceil(parsedate_to_datetime(value).timestamp() - time())
        return max(0, min(seconds, 86400))
    except (TypeError, ValueError, OverflowError, OSError):
        return 0


def retry_delay(exc, retries):
    return max(exc.retry_after, min(900, 60 * 2 ** min(4, retries))) + random.randint(0, 20)


@lru_cache(maxsize=2)
def _redis(url):
    return Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2)


def _store():
    return _redis(settings.CELERY_BROKER_URL)


@contextmanager
def _available():
    try:
        yield
    except RedisError:
        raise OmniRouteError("Control de tráfico temporalmente inaccesible.",
                             category="omniroute.guard_unavailable", retry_after=60) from None


def _route_key(model):
    return "ramper:gateway:route:" + sha256(model.encode()).hexdigest()


def route_allowed(stage, model):
    # NVIDIA's free endpoint disallows private data. Only organization
    # receives exclusively public listing data, without profile search terms.
    if model.lower() == "openrouter/nvidia/nemotron-3-ultra-550b-a55b:free":
        return stage == "organization"
    if stage not in {"profile_evidence", "scoring"}:
        return True
    return model.lower().partition("/")[0] not in {"cf", "@cf", "cloudflare", "cloudflare-workers-ai"}


def choose_route(stage):
    routes = settings.OMNIROUTE_ROUTES.get(stage) or (settings.OMNIROUTE_MODEL.strip(),)
    routes = tuple(model for model in routes if route_allowed(stage, model))
    if not routes:
        raise OmniRouteError("Sin rutas autorizadas para la etapa.", category="configuration")
    if not settings.OMNIROUTE_GUARDS:
        return routes[0]
    waits = []
    with _available():
        for route in routes:
            ttl = _store().ttl(_route_key(route))
            if ttl < 0:
                return route
            waits.append(max(1, ttl))
    raise OmniRouteError("Rutas de OmniRoute en pausa.", category="omniroute.cooldown",
                         retry_after=min(waits))


@contextmanager
def admission(model):
    if not settings.OMNIROUTE_GUARDS:
        yield
        return
    with _available():
        store = _store()
        for index in range(settings.OMNIROUTE_CONCURRENCY):
            lock = store.lock(f"ramper:gateway:slot:{index}", timeout=settings.OMNIROUTE_TIMEOUT_SECONDS + 60)
            if lock.acquire(blocking=False):
                break
        else:
            raise OmniRouteError("OmniRoute ocupado.", category="omniroute.busy", retry_after=30)
    try:
        with _available():
            ttl = store.ttl(_route_key(model))
            if ttl >= 0:
                raise OmniRouteError("Ruta en pausa.", category="omniroute.cooldown", retry_after=max(1, ttl))
        yield
    except OmniRouteError as exc:
        pause = PAUSES.get(exc.category)
        if model.lower().startswith("openrouter/") and exc.category == "omniroute.http_404":
            # A missing endpoint affects this route across stages, unlike a
            # bad completion. Keep 404 distinct from quota and schema errors.
            pause = 1800
        if pause:
            exc.retry_after = max(pause, exc.retry_after)
            try:
                # A second in-flight failure must never shorten a provider's pause.
                store.eval("if redis.call('ttl',KEYS[1]) < tonumber(ARGV[1]) then "
                           "redis.call('set',KEYS[1],1,'EX',ARGV[1]) end", 1, _route_key(model), exc.retry_after)
            except RedisError:
                logger.warning("gateway_pause_unavailable")
        raise
    finally:
        try:
            lock.release()
        except RedisError:
            logger.warning("gateway_lease_expired_or_unavailable")


@contextmanager
def extraction_window(revision_id, version):
    """Called under the revision row lock, only on an evidence cache miss."""
    if not settings.OMNIROUTE_GUARDS:
        yield
        return
    key = f"ramper:gateway:cv:{revision_id}:{version}"
    with _available():
        store = _store()
        ttl = store.ttl(key)
        if ttl >= 0:
            raise OmniRouteError("Extracción de esta revisión en pausa.", category="evidence.cooldown",
                                 retry_after=max(1, ttl))
    try:
        yield
    except OmniRouteError as exc:
        if exc.category not in {"omniroute.busy", "omniroute.cooldown", "omniroute.guard_unavailable"}:
            try:
                failures = store.incr(key + ":failures")
                store.expire(key + ":failures", 86400)
                exc.retry_after = max(exc.retry_after, min(3600, 300 * 2 ** min(4, failures - 1)))
                store.set(key, 1, ex=exc.retry_after)
            except RedisError:
                logger.warning("evidence_pause_unavailable")
        raise
    else:
        try:
            store.delete(key + ":failures")
        except RedisError:
            logger.warning("evidence_reset_unavailable")


def extraction_paused(revision_id, version):
    if not settings.OMNIROUTE_GUARDS:
        return False
    try:
        return _store().ttl(f"ramper:gateway:cv:{revision_id}:{version}") >= 0
    except RedisError:
        # Admission will fail closed in the worker. Keep expiry processing live.
        return False


def should_retry(exc, retries, limit):
    return not exc.exhausted and retries < limit and exc.category not in {
        "configuration", "omniroute.http_400", "omniroute.http_401",
        "omniroute.http_403", "omniroute.http_404", "omniroute.http_422",
        "evidence.source_limit", "evidence.source_empty", "evidence.coverage_limit",
    }


# Synthetic scoring accepted 27,561 UTF-8 bytes. At 29,050 a probe timed
# out, and a previous 30,207-byte request got 413. Not a token guarantee.
GROQ_SCORE_INPUT_BYTES = 27 * 1024


def primary_route(stage, *, input_bytes=0):
    """Rotate explicit routes across workers. Never probe providers to select one."""
    pool = settings.OMNIROUTE_PRIMARY_POOL
    backup = settings.OMNIROUTE_BACKUP_MODEL
    reserved = {"cx", "codex", "openai-codex", backup.partition("/")[0].lower()}
    if (not pool or not backup or "/" not in backup or not route_allowed(stage, backup) or
            any("/" not in route or route.partition("/")[0].lower() in reserved
                or route.lower() in {"openrouter/openrouter/free", "openrouter/free"}
                for route in pool)):
        raise OmniRouteError("Se requieren rutas directas y un respaldo separado.", category="configuration")
    pool = tuple(model for model in pool if route_allowed(stage, model))
    if stage == "scoring" and input_bytes > GROQ_SCORE_INPUT_BYTES:
        pool = tuple(model for model in pool if model.lower() != "groq/openai/gpt-oss-120b")
    if not pool:
        return None
    if not settings.OMNIROUTE_GUARDS:
        return random.choice(pool)
    with _available():
        store = _store()
        start = (store.incr(f"ramper:gateway:rotation:{stage}") - 1) % len(pool)
        for model in pool[start:] + pool[:start]:
            if store.ttl(_route_key(model)) < 0 and store.ttl(_quality_key(stage, model)) < 0:
                return model
    return None


def _quality_key(stage, model):
    return f"{_route_key(model)}:quality:{stage}"


def record_primary_success(stage, model):
    """A valid score ends the failure streak. Never release an active pause."""
    if stage != "scoring" or not settings.OMNIROUTE_GUARDS:
        return
    key = _quality_key(stage, model)
    try:
        _store().eval(
            "if redis.call('exists',KEYS[1]) == 0 then return redis.call('del',KEYS[2]) end return 0",
            2, key, key + ":failures",
        )
    except RedisError:
        # A bookkeeping failure must not repeat an already validated request.
        logger.warning("gateway_quality_reset_unavailable")


def can_fallback(stage, model, exc):
    if exc.category in {"configuration", "omniroute.busy", "omniroute.guard_unavailable",
                        "omniroute.http_401", "omniroute.http_403"}:
        return False
    if settings.OMNIROUTE_GUARDS and stage == "scoring" and exc.category in {
        "omniroute.timeout", "omniroute.connection", "omniroute.http_502",
        "omniroute.http_503", "omniroute.http_504",
    }:
        # Additional scoring-only circuit. Admission already respects Retry-After.
        key = _quality_key(stage, model)
        with _available():
            _store().eval("""
                local count = redis.call('incr', KEYS[2])
                redis.call('expire', KEYS[2], 1800)
                if count >= 2 then
                    local delay = count == 2 and 300 or 900
                    if redis.call('ttl', KEYS[1]) < delay then
                        redis.call('set', KEYS[1], 1, 'EX', delay)
                    end
                end
            """, 2, key, key + ":failures")
    if model.lower().startswith("openrouter/") and exc.category == "omniroute.http_404":
        return True  # Admission already paused the route.
    if settings.OMNIROUTE_GUARDS and exc.category not in PAUSES and exc.category != "omniroute.cooldown":
        with _available():
            store = _store()
            key = _quality_key(stage, model)
            delay = 300
            if stage == "scoring" and exc.category in {
                "validation.invalid", "omniroute.truncated", "omniroute.invalid_json",
                "omniroute.invalid_shape", "omniroute.http_400", "omniroute.http_413",
            }:
                # Count recent failures per route, never change provider quota cooldowns.
                with store.pipeline() as pipe:
                    count, _ = pipe.incr(key + ":failures").expire(key + ":failures", 300).execute()
                delay = (8, 30, 120, 300)[min(count, 4) - 1]
            store.set(key, 1, ex=delay)
    return True
