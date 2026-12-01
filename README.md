# 🌫️ Urban Air Quality Assistant
![CI](../../actions/workflows/ci.yml/badge.svg)

Live AQI + pollutant breakdown for any city, 24-hour trend, best outdoor window, and persona-based
health advice powered by **Gemini 2.5 Flash**. Data: **Open-Meteo** (no key needed).

**Live app:** https://urban-air-quality-assistant-8svfxc327vymyezknbqumd.streamlit.app/

## Architecture
```mermaid
flowchart LR
  U[User] --> A[app.py Streamlit]
  A --> S[aqi_service: Open-Meteo]
  A --> G[gemini_advisor: Gemini]
  A --> T[utils: sanitize, AQI bands, safe window]
```

## Features
- Live AQI and PM2.5/PM10/NO₂/O₃/CO/SO₂, 24h chart, best 2-hour window
- 4 personas + free-text questions; rule-based fallback if Gemini fails
- `@st.cache_data` (30 min TTL) on API and Gemini calls
- Input sanitization against prompt injection; secrets never committed
- High-contrast theme, labelled widgets, logical heading hierarchy
- Offline `pytest` suite with mocks + GitHub Actions CI

## Run locally
```bash
pip install -r requirements.txt
cp .env.example .env   # paste your real GEMINI_API_KEY into .env
pytest -q
streamlit run app.py
```

## Deploy
share.streamlit.io → Create app → main file `app.py` → Secrets: `GEMINI_API_KEY = "..."`.

Verify your key: `python check_key.py` (also shown live in the app sidebar).

*Informational only; not medical advice.*
