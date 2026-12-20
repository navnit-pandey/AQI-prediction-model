from __future__ import annotations

from datetime import datetime, timezone
import logging
import threading
from typing import Any

import requests


class ProviderError(Exception):
    pass


class OpenWeatherClient:
    def __init__(self, api_key: str, timeout_seconds: float = 12.0) -> None:
        self._api_key = api_key
        self._timeout = timeout_seconds
        self._local = threading.local()
        self._logger = logging.getLogger(__name__)

    def _get_session(self) -> requests.Session:
        session = getattr(self._local, "session", None)
        if session is None:
            session = requests.Session()
            self._local.session = session
        return session

    def _get(self, url: str, params: dict[str, Any], *, include_api_key: bool = True, timeout: float | None = None) -> Any:
        request_params = {**params, "appid": self._api_key} if include_api_key else dict(params)
        effective_timeout = self._timeout if timeout is None else timeout
        try:
            response = self._get_session().get(url, params=request_params, timeout=effective_timeout)
            response.raise_for_status()
            return response.json()
        except requests.Timeout as exc:
            self._logger.warning("Upstream request timeout for %s", url)
            raise ProviderError("Upstream weather provider timed out.") from exc
        except requests.RequestException as exc:
            self._logger.warning("Upstream request failed for %s", url)
            raise ProviderError("Upstream weather provider request failed.") from exc

    def geocode_city(self, city: str) -> dict[str, Any]:
        data = self._get(
            "https://api.openweathermap.org/geo/1.0/direct",
            {"q": city, "limit": 1},
        )
        if not isinstance(data, list) or not data:
            raise ProviderError("City not found.")
        first = data[0]
        return {
            "lat": float(first["lat"]),
            "lon": float(first["lon"]),
            "name": first.get("name", city),
            "country": first.get("country", ""),
        }

    def fetch_air_pollution_history(self, lat: float, lon: float, start: datetime, end: datetime) -> list[dict[str, Any]]:
        payload = self._get(
            "https://api.openweathermap.org/data/2.5/air_pollution/history",
            {"lat": lat, "lon": lon, "start": int(start.timestamp()), "end": int(end.timestamp())},
        )
        records = payload.get("list", []) if isinstance(payload, dict) else []
        return records if isinstance(records, list) else []

    def fetch_bulk_air_pollution_history(
        self,
        lat: float,
        lon: float,
        start: datetime,
        end: datetime,
    ) -> list[dict[str, Any]]:
        """Fetch full hourly pollutant history in a single call via Open-Meteo Air Quality API."""
        payload = self._get(
            "https://air-quality-api.open-meteo.com/v1/air-quality",
            {
                "latitude": lat,
                "longitude": lon,
                "hourly": "pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,sulphur_dioxide,ozone",
                "start_date": start.strftime("%Y-%m-%d"),
                "end_date": end.strftime("%Y-%m-%d"),
                "timezone": "UTC",
            },
            include_api_key=False,
        )
        hourly = payload.get("hourly") if isinstance(payload, dict) else None
        if not isinstance(hourly, dict):
            return []

        times = hourly.get("time") or []
        pm25_list = hourly.get("pm2_5") or []
        pm10_list = hourly.get("pm10") or []
        co_list = hourly.get("carbon_monoxide") or []
        no2_list = hourly.get("nitrogen_dioxide") or []
        so2_list = hourly.get("sulphur_dioxide") or []
        o3_list = hourly.get("ozone") or []

        records: list[dict[str, Any]] = []
        for idx, time_str in enumerate(times):
            pm25 = pm25_list[idx] if idx < len(pm25_list) else None
            pm10 = pm10_list[idx] if idx < len(pm10_list) else None
            if pm25 is None and pm10 is None:
                continue
            try:
                dt_obj = datetime.fromisoformat(str(time_str)).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            records.append(
                {
                    "dt": int(dt_obj.timestamp()),
                    "components": {
                        "pm2_5": pm25,
                        "pm10": pm10,
                        "co": co_list[idx] if idx < len(co_list) else None,
                        "no2": no2_list[idx] if idx < len(no2_list) else None,
                        "so2": so2_list[idx] if idx < len(so2_list) else None,
                        "o3": o3_list[idx] if idx < len(o3_list) else None,
                    },
                }
            )
        return records

    def fetch_current_air_pollution(self, lat: float, lon: float) -> dict[str, Any]:
        payload = self._get(
            "https://api.openweathermap.org/data/2.5/air_pollution",
            {"lat": lat, "lon": lon},
        )
        return payload if isinstance(payload, dict) else {}

    def fetch_current_weather(self, lat: float, lon: float) -> dict[str, Any]:
        payload = self._get(
            "https://api.openweathermap.org/data/2.5/weather",
            {"lat": lat, "lon": lon, "units": "metric"},
        )
        return payload if isinstance(payload, dict) else {}
