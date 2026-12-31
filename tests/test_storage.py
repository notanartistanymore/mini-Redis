from concurrent.futures import ThreadPoolExecutor

import pytest
import storage
from storage import Storage


@pytest.fixture
def clock(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(storage, "monotonic", lambda: now[0])
    return now


def test_put_get_delete():
    s = Storage()
    s.put("a", "")
    assert s.get("a") == ""
    s.put("a", "new")
    assert s.get("a") == "new"
    s.delete("a")
    s.delete("a")
    with pytest.raises(KeyError):
        s.get("a")


def test_ttl_and_prefix(clock):
    s = Storage()
    s.put("user:1", "a", 5)
    s.put("user:2", "b")
    s.put("other", "c")
    assert dict(s.list("user:")) == {"user:1": "a", "user:2": "b"}
    clock[0] += 5
    assert dict(s.list("user:")) == {"user:2": "b"}
    with pytest.raises(KeyError):
        s.get("user:1")


def test_overwrite_resets_ttl(clock):
    s = Storage()
    s.put("a", "old", 1)
    s.put("a", "new", 0)
    clock[0] += 10
    assert s.get("a") == "new"
    s.put("a", "newer", 1)
    clock[0] += 1
    with pytest.raises(KeyError):
        s.get("a")


def test_lru_get_put_and_list():
    s = Storage()
    for i in range(10):
        s.put(str(i), str(i))
    s.get("0")
    s.put("1", "updated")
    s.list("2")  # List does not refresh LRU.
    s.put("10", "10")
    assert len(s.list()) == 10
    with pytest.raises(KeyError):
        s.get("2")
    assert s.get("0") == "0"
    assert s.get("1") == "updated"


def test_expired_entries_do_not_evict_live_keys(clock):
    s = Storage()
    for i in range(9):
        s.put(str(i), "live")
    s.put("expired", "x", 1)
    clock[0] += 1
    s.put("new", "x")
    assert len(s.list()) == 10
    assert s.get("0") == "live"


def test_negative_ttl():
    s = Storage()
    with pytest.raises(ValueError):
        s.put("a", "b", -1)
    assert s.list() == []


def test_concurrent_storage():
    s = Storage()
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(lambda i: s.put(str(i), str(i)), range(200)))
    result = s.list()
    assert len(result) == 10
    assert all(key == value for key, value in result)
