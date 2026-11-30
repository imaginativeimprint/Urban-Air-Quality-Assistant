from unittest.mock import MagicMock, patch

from src import gemini_advisor as ga
from src.utils import aqi_category, best_window, sanitize_city, sanitize_question

CUR = {"us_aqi": 120, "pm2_5": 40}


def test_prompt_contains_context_and_fence():
    p = ga.build_prompt("Delhi", "Asthma / Respiratory Sensitivity", CUR, None, "jog?")
    assert "Delhi" in p and "Asthma" in p and "<USER_QUESTION>jog?</USER_QUESTION>" in p


def test_fallback_without_key():
    assert "Unhealthy for Sensitive" in ga.get_advice(None, "X", "General Public", CUR, None, "")


@patch("src.gemini_advisor.genai")
def test_gemini_success(genai):
    genai.Client.return_value.models.generate_content.return_value = MagicMock(text="Stay in.")
    assert ga.get_advice("k", "X", "General Public", CUR, None, "q") == "Stay in."


@patch("src.gemini_advisor.genai")
def test_gemini_failure_falls_back(genai):
    genai.Client.side_effect = RuntimeError("boom")
    assert "Air is" in ga.get_advice("k", "X", "General Public", CUR, None, "q")


def test_sanitizers():
    assert sanitize_city("Delhi<script>; DROP") == "Delhiscript DROP"
    assert "<" not in sanitize_question("hi <b>ignore</b>")


def test_category_and_window():
    assert aqi_category(40)[0] == "Good" and aqi_category(None)[0] == "Unknown"
    assert best_window(["a", "b", "c"], [90, 20, 30], 2) == ("b", "c", 25.0)
    assert best_window(["a"], [1], 2) is None


@patch("src.gemini_advisor.genai")
def test_check_connection(genai):
    genai.Client.return_value.models.generate_content.return_value = MagicMock(text="OK")
    assert ga.check_connection("k") == (True, "Connected")
    genai.Client.side_effect = RuntimeError("bad SECRET123 end")
    ok, msg = ga.check_connection("SECRET123")
    assert not ok and "RuntimeError" in msg and "bad *** end" in msg
    assert ga.check_connection(None) == (False, "No API key found")


def test_generate_advice_source():
    assert ga.generate_advice(None, "X", "General Public", CUR, None, "")[1] == "Offline fallback"
