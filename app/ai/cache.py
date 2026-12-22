"""In-memory cache for validated AI responses (M4, T35).

Keys combine operation, prompt version, language, provider/model, the system
instruction and the full prompt. Changing a prompt or its version therefore
produces new keys, so stale answers are never reused. Only validated AI text
is cached; template fallbacks are not, so AI is retried on the next request.

A process-local dict is enough for a single local FastAPI app; no Redis.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from concurrent.futures import Future

DEFAULT_MAX_ENTRIES = 256
DEFAULT_TTL_SECONDS = 24 * 60 * 60


def make_cache_key(**parts: str) -> str:
    """Stable SHA-256 key for the given named parts."""
    payload = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class ResponseCache:
    """Small thread-safe LRU cache with a time-to-live per entry.

    FastAPI runs sync endpoints in a thread pool, so every operation on the
    shared ``OrderedDict`` is guarded by a lock.
    """

    def __init__(
        self,
        max_entries: int = DEFAULT_MAX_ENTRIES,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._entries: OrderedDict[str, tuple[float, str]] = OrderedDict()
        self._lock = threading.Lock()
        self._pending: dict[str, Future[str | None]] = {}

    def _lookup(self, key: str) -> str | None:
        """Read an entry; the caller holds the lock."""
        entry = self._entries.get(key)
        if entry is None:
            return None
        stored_at, value = entry
        if self._clock() - stored_at > self.ttl_seconds:
            del self._entries[key]
            return None
        self._entries.move_to_end(key)
        return value

    def get(self, key: str) -> str | None:
        with self._lock:
            return self._lookup(key)

    def get_or_create(self, key: str, create: Callable[[], str | None]) -> str | None:
        """Cached value, or the result of ``create``; ``None`` is never stored.

        Identical requests that arrive while ``create`` runs wait for its result
        (also when it is ``None``) instead of calling the model again.
        """
        with self._lock:
            value = self._lookup(key)
            if value is not None:
                return value
            pending = self._pending.get(key)
            owner = pending is None
            if pending is None:
                pending = self._pending[key] = Future()
        if not owner:
            return pending.result()

        try:
            value = create()
            if value is not None:
                self.set(key, value)
        except BaseException as exc:
            pending.set_exception(exc)
            raise
        else:
            pending.set_result(value)
            return value
        finally:
            with self._lock:
                self._pending.pop(key, None)

    def set(self, key: str, value: str) -> None:
        with self._lock:
            self._entries[key] = (self._clock(), value)
            self._entries.move_to_end(key)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)


_default_cache = ResponseCache()


def get_default_cache() -> ResponseCache:
    """Process-wide cache shared by all AI explanations."""
    return _default_cache
