"""Helpers: input sanitization, AQI categories, safe-window finder."""
import re
from typing import List, Optional, Tuple

_CITY_RE = re.compile(r"[^\w\s,.'-]", re.UNICODE)

AQI_BANDS = [
    (50, "Good", "#2e7d32"),
    (100, "Moderate", "#9a6700"),
    (150, "Unhealthy for Sensitive Groups", "#b35400"),
    (200, "Unhealthy", "#c62828"),
    (300, "Very Unhealthy", "#7b1fa2"),
    (10**6, "Hazardous", "#5d0000"),
]

PERSONAS = [
    "General Public",
    "Asthma / Respiratory Sensitivity",
    "Outdoor Runner / Cyclist",
    "Elderly / Children",
]


def sanitize_city(text: str, max_len: int = 60) -> str:
    """Strip unsafe characters from a city name (blocks prompt/URL injection)."""
    cleaned = _CITY_RE.sub("", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()[:max_len]


def sanitize_question(text: str, max_len: int = 300) -> str:
    """Trim a free-text question and remove control chars and prompt delimiters."""
    cleaned = re.sub(r"[\x00-\x1f\x7f<>`{}]", " ", text or "")
    return re.sub(r"\s+", " ", cleaned).strip()[:max_len]


def aqi_category(aqi: Optional[float]) -> Tuple[str, str]:
    """Return (label, hex colour) for a US AQI value."""
    if aqi is None:
        return "Unknown", "#555555"
    for limit, label, colour in AQI_BANDS:
        if aqi <= limit:
            return label, colour
    return "Hazardous", "#5d0000"


def best_window(times: List[str], values: List[Optional[float]], hours: int = 2
                ) -> Optional[Tuple[str, str, float]]:
    """Find the consecutive `hours`-long window with the lowest mean AQI."""
    pairs = [(t, v) for t, v in zip(times, values) if v is not None]
    if hours < 1 or len(pairs) < hours:
        return None
    best = None
    for i in range(len(pairs) - hours + 1):
        chunk = pairs[i:i + hours]
        mean = sum(v for _, v in chunk) / hours
        if best is None or mean < best[2]:
            best = (chunk[0][0], chunk[-1][0], round(mean, 1))
    return best
