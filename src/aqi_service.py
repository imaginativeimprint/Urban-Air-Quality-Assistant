"""Fetch and validate live air-quality data from Open-Meteo (no API key)."""
from typing import Any, Dict

import requests

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
POLLUTANTS = ["pm2_5", "pm10", "nitrogen_dioxide", "ozone", "carbon_monoxide", "sulphur_dioxide"]
TIMEOUT = 10


class AQIError(Exception):
    """Raised when location or air-quality data cannot be retrieved."""


def geocode(city: str) -> Dict[str, Any]:
    """Resolve a city name to coordinates."""
    if not city:
        raise AQIError("Please enter a city name.")
    try:
        r = requests.get(GEO_URL, params={"name": city, "count": 1}, timeout=TIMEOUT)
        r.raise_for_status()
        results = r.json().get("results")
    except (requests.RequestException, ValueError) as exc:
        raise AQIError("Location service unavailable.") from exc
    if not results:
        raise AQIError(f"City '{city}' not found.")
    top = results[0]
    return {"name": top["name"], "country": top.get("country", ""),
            "lat": top["latitude"], "lon": top["longitude"]}


def fetch_air_quality(lat: float, lon: float) -> Dict[str, Any]:
    """Fetch current + hourly air quality for coordinates."""
    fields = ",".join(POLLUTANTS + ["us_aqi"])
    params = {"latitude": lat, "longitude": lon, "current": fields, "hourly": fields,
              "forecast_days": 2, "timezone": "auto"}
    try:
        r = requests.get(AQ_URL, params=params, timeout=TIMEOUT)
        r.raise_for_status()
        data = r.json()
    except (requests.RequestException, ValueError) as exc:
        raise AQIError("Air-quality service unavailable.") from exc
    if "current" not in data or "hourly" not in data:
        raise AQIError("Unexpected air-quality response.")
    return data


def get_city_air_quality(city: str) -> Dict[str, Any]:
    """Geocode a city and return its air-quality payload plus location."""
    loc = geocode(city)
    data = fetch_air_quality(loc["lat"], loc["lon"])
    data["location"] = loc
    return data


def next_24h(data: Dict[str, Any]) -> Dict[str, list]:
    """Slice the hourly series to the next 24 hours from the current time."""
    hourly = data["hourly"]
    now = data["current"].get("time", "")
    start = next((i for i, t in enumerate(hourly["time"]) if t >= now), 0)
    return {k: v[start:start + 24] for k, v in hourly.items()}
