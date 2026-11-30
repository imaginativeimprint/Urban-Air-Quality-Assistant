from unittest.mock import MagicMock, patch

import pytest
import requests

from src import aqi_service as svc


def _resp(payload):
    m = MagicMock()
    m.json.return_value = payload
    m.raise_for_status.return_value = None
    return m


@patch("src.aqi_service.requests.get")
def test_geocode_ok(get):
    get.return_value = _resp({"results": [{"name": "Pune", "country": "India",
                                           "latitude": 18.5, "longitude": 73.8}]})
    assert svc.geocode("Pune")["lat"] == 18.5


@patch("src.aqi_service.requests.get")
def test_geocode_not_found(get):
    get.return_value = _resp({})
    with pytest.raises(svc.AQIError):
        svc.geocode("Nowhereville")


def test_geocode_empty():
    with pytest.raises(svc.AQIError):
        svc.geocode("")


@patch("src.aqi_service.requests.get", side_effect=requests.ConnectionError)
def test_network_error(_):
    with pytest.raises(svc.AQIError):
        svc.fetch_air_quality(1, 1)


@patch("src.aqi_service.requests.get")
def test_bad_payload(get):
    get.return_value = _resp({"foo": 1})
    with pytest.raises(svc.AQIError):
        svc.fetch_air_quality(1, 1)


def test_next_24h():
    data = {"current": {"time": "2026-01-01T02:00"},
            "hourly": {"time": [f"2026-01-01T0{i}:00" for i in range(5)], "us_aqi": [1, 2, 3, 4, 5]}}
    assert svc.next_24h(data)["us_aqi"] == [3, 4, 5]
