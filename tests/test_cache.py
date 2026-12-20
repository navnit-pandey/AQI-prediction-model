import unittest
from datetime import datetime, timedelta

from backend.cache import TTLCache


class TestTTLCache(unittest.TestCase):
    def test_expired_keys_are_removed_on_write(self) -> None:
        cache = TTLCache[int](max_entries=2)
        cache.set("expired", 1, 30)
        cache._store["expired"].expires_at = datetime.utcnow() - timedelta(seconds=1)
        cache.set("live", 2, 30)
        self.assertNotIn("expired", cache._store)
        self.assertEqual(cache.get("live"), 2)

    def test_evicts_least_recently_used(self) -> None:
        cache = TTLCache[int](max_entries=2)
        cache.set("a", 1, 30)
        cache.set("b", 2, 30)
        self.assertEqual(cache.get("a"), 1)
        cache.set("c", 3, 30)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)

    def test_update_keeps_other_entry(self) -> None:
        cache = TTLCache[int](max_entries=2)
        cache.set("a", 1, 30)
        cache.set("b", 2, 30)
        cache.set("a", 3, 30)
        self.assertEqual(cache.get("b"), 2)
        self.assertEqual(cache.get("a"), 3)

    def test_capacity_must_be_positive(self) -> None:
        with self.assertRaises(ValueError):
            TTLCache(max_entries=0)
