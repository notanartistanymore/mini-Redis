from collections import OrderedDict
from dataclasses import dataclass
from threading import Lock
from time import monotonic


@dataclass(frozen=True)
class Entry:
    value: str
    expires_at: float | None


class Storage:
    def __init__(self) -> None:
        self._data: OrderedDict[str, Entry] = OrderedDict()
        self._lock = Lock()
        self._capacity = 10

    def _purge_expired(self, now: float) -> None:
        # Called only while holding the lock. At most ten entries to scan.
        expired = [
            key for key, entry in self._data.items()
            if entry.expires_at is not None and entry.expires_at <= now
        ]
        for key in expired:
            del self._data[key]

    def put(self, key: str, value: str, ttl_seconds: int = 0) -> None:
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be non-negative")
        with self._lock:
            now = monotonic()
            self._purge_expired(now)
            expires_at = now + ttl_seconds if ttl_seconds else None
            self._data[key] = Entry(value, expires_at)
            self._data.move_to_end(key)
            if len(self._data) > self._capacity:
                self._data.popitem(last=False)

    def get(self, key: str) -> str:
        with self._lock:
            self._purge_expired(monotonic())
            entry = self._data[key]
            self._data.move_to_end(key)
            return entry.value

    def delete(self, key: str) -> None:
        with self._lock:
            self._purge_expired(monotonic())
            self._data.pop(key, None)

    def list(self, prefix: str = "") -> list[tuple[str, str]]:
        with self._lock:
            self._purge_expired(monotonic())
            return [
                (key, entry.value) for key, entry in self._data.items()
                if key.startswith(prefix)
            ]
