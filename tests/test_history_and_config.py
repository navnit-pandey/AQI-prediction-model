from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
import unittest
from unittest.mock import MagicMock, patch

from backend.config import Settings, get_settings
from backend.openweather import OpenWeatherClient, ProviderError
from backend.services import AqiService


def _make_settings(**overrides: object) -> Settings:
    defaults: dict[str, object] = {
        "openweather_api_key": "test-key",
        "debug": False,
        "host": "127.0.0.1",
        "port": 5000,
        "request_timeout_seconds": 5.0,
        "history_days": 45,
        "history_batch_days": 15,
        "cors_allowed_origins": ["http://localhost:3000"],
        "rate_limit_per_minute": 30,
        "max_city_length": 80,
        "min_observed_days": 30,
        "geocode_ttl_seconds": 60,
        "history_ttl_seconds": 60,
        "predict_ttl_seconds": 60,
        "metro_ttl_seconds": 60,
    }
    defaults.update(overrides)
    return Settings(**defaults)  # type: ignore[arg-type]


class TestConfigDotenv(unittest.TestCase):
    def test_get_settings_respects_existing_env_over_dotenv(self) -> None:
        with patch.dict(os.environ, {"OPENWEATHER_API_KEY": "explicit-key"}, clear=False):
            settings = get_settings()
            self.assertEqual(settings.openweather_api_key, "explicit-key")


class TestOpenWeatherBulkHistory(unittest.TestCase):
    def test_parses_open_meteo_hourly_payload_and_skips_missing_particulates(self) -> None:
        client = OpenWeatherClient(api_key="test-key", timeout_seconds=5.0)
        fake_payload = {
            "hourly": {
                "time": ["2026-12-19T00:00", "2026-12-19T01:00"],
                "pm2_5": [42.0, None],
                "pm10": [80.0, None],
                "carbon_monoxide": [500.0, 400.0],
                "nitrogen_dioxide": [None, 20.0],
                "sulphur_dioxide": [10.0, 10.0],
                "ozone": [30.0, 30.0],
            }
        }
        with patch.object(client, "_get", return_value=fake_payload) as mock_get:
            now = datetime(2026, 12, 20, tzinfo=timezone.utc)
            records = client.fetch_bulk_air_pollution_history(
                28.6139, 77.2090, now - timedelta(days=2), now
            )

        mock_get.assert_called_once()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["components"]["pm2_5"], 42.0)
        self.assertIsNone(records[0]["components"]["no2"])


class TestAqiServiceHistoryFallback(unittest.TestCase):
    def _build_daily_records(self, days: int) -> list[dict[str, object]]:
        now = datetime.now(timezone.utc)
        records: list[dict[str, object]] = []
        for offset in range(days, -1, -1):
            ts = int((now - timedelta(days=offset)).timestamp())
            records.append(
                {
                    "dt": ts,
                    "components": {
                        "pm2_5": 35.0 + (offset % 10),
                        "pm10": 60.0 + (offset % 15),
                        "co": 450.0,
                        "no2": None,
                        "so2": 12.0,
                        "o3": 40.0,
                    },
                }
            )
        return records

    def test_predict_succeeds_with_bulk_history_and_none_subpollutant(self) -> None:
        settings = _make_settings(history_days=45, min_observed_days=30)
        client = MagicMock()
        client.geocode_city.return_value = {
            "lat": 28.6139,
            "lon": 77.2090,
            "name": "Delhi",
            "country": "IN",
        }
        client.fetch_bulk_air_pollution_history.return_value = self._build_daily_records(45)

        service = AqiService(settings=settings, weather_client=client)
        result = service.predict("delhi")

        self.assertEqual(result["city"], "Delhi")
        self.assertEqual(len(result["predictions"]), 5)
        self.assertEqual(len(result["history"]), 11)
        client.fetch_air_pollution_history.assert_not_called()

    def test_predict_falls_back_to_batched_history_when_bulk_fails(self) -> None:
        settings = _make_settings(history_days=45, history_batch_days=15, min_observed_days=30)
        client = MagicMock()
        client.geocode_city.return_value = {
            "lat": 28.6139,
            "lon": 77.2090,
            "name": "Delhi",
            "country": "IN",
        }
        client.fetch_bulk_air_pollution_history.side_effect = ProviderError("bulk timeout")
        all_records = self._build_daily_records(45)

        def _batch(_lat: float, _lon: float, start: datetime, end: datetime) -> list[dict[str, object]]:
            start_ts = int(start.timestamp())
            end_ts = int(end.timestamp())
            return [r for r in all_records if start_ts <= int(r["dt"]) <= end_ts]

        client.fetch_air_pollution_history.side_effect = _batch

        service = AqiService(settings=settings, weather_client=client)
        result = service.predict("delhi")

        self.assertEqual(result["city"], "Delhi")
        self.assertEqual(len(result["predictions"]), 5)
        self.assertGreaterEqual(client.fetch_air_pollution_history.call_count, 3)


if __name__ == "__main__":
    unittest.main()
