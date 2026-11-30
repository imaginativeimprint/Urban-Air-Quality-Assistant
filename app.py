"""Urban Air Quality Assistant - Streamlit UI."""
import html
import os

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from src.aqi_service import AQIError, get_city_air_quality, next_24h
from src.gemini_advisor import MODEL, check_connection, generate_advice
from src.utils import PERSONAS, aqi_category, best_window, sanitize_city, sanitize_question

load_dotenv()  # local runs: read GEMINI_API_KEY from .env (ignored by git)
st.set_page_config(page_title="Urban Air Quality Assistant", page_icon="🌫️", layout="wide")

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;800&display=swap');
html,body,[class*="css"],.stMarkdown{font-family:'Poppins',system-ui,sans-serif}
.stApp{background:linear-gradient(160deg,#e8f0fe 0%,#f7fbff 45%,#eaf7f1 100%)}
.block-container{padding-top:1.2rem;max-width:1150px}
h1{font-weight:800!important;color:#0B2545!important}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes drift{0%{background-position:0 0}100%{background-position:200% 0}}
.hero{position:relative;overflow:hidden;border-radius:24px;padding:30px 36px;color:#fff;display:flex;
 justify-content:space-between;align-items:center;flex-wrap:wrap;gap:18px;
 box-shadow:0 14px 34px rgba(11,37,69,.28);animation:rise .6s ease both}
.hero:after{content:"";position:absolute;inset:0;pointer-events:none;
 background:radial-gradient(circle at 85% 20%,rgba(255,255,255,.22),transparent 45%)}
.hero h2{margin:0;font-size:1.9rem;font-weight:800;color:#fff}
.hero p{margin:6px 0 0;font-size:1rem;opacity:.95}
.badge{background:rgba(255,255,255,.22);border:2px solid #fff;border-radius:999px;padding:6px 18px;
 font-weight:700;display:inline-block;margin-top:12px}
.aqi{font-size:5.4rem;font-weight:800;line-height:1;text-align:center;z-index:1}
.aqi small{display:block;font-size:.85rem;font-weight:600;letter-spacing:.16em}
.scale{position:relative;height:14px;border-radius:10px;margin:22px 4px 8px;
 background:linear-gradient(90deg,#2e7d32 0 16.6%,#9a6700 16.6% 33.3%,#b35400 33.3% 50%,#c62828 50% 66.6%,#7b1fa2 66.6% 83.3%,#5d0000 83.3%)}
.scale b{position:absolute;top:-8px;width:6px;height:30px;background:#0B2545;border:2px solid #fff;
 border-radius:4px;box-shadow:0 2px 6px rgba(0,0,0,.4)}
.scale-l{display:flex;justify-content:space-between;font-size:.75rem;color:#334;margin:0 4px 6px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(165px,1fr));gap:16px;margin:14px 0 22px}
.card{background:rgba(255,255,255,.85);backdrop-filter:blur(6px);border:1px solid #d5dbe5;border-radius:18px;
 padding:16px 18px;box-shadow:0 4px 14px rgba(20,40,80,.08);transition:transform .2s,box-shadow .2s;
 animation:rise .7s ease both}
.card:hover{transform:translateY(-4px);box-shadow:0 10px 22px rgba(20,40,80,.16)}
.card .n{font-weight:600;color:#111}.card .i{font-size:1.4rem;float:right}
.card .v{font-size:1.9rem;font-weight:800;color:#0B2545}
.card .u{font-size:.78rem;color:#444}
.bar{height:9px;background:#e3e8ef;border-radius:6px;margin-top:10px;overflow:hidden}
.bar i{display:block;height:100%;border-radius:6px}
.win{background:#e8f5e9;border-left:6px solid #2e7d32;border-radius:12px;padding:14px 18px;color:#111;
 font-weight:600;margin:6px 0 14px}
.pill{display:inline-block;border-radius:999px;padding:4px 14px;font-size:.82rem;font-weight:700;margin-bottom:8px}
.pill.ai{background:#e3f2fd;color:#0B3C74;border:1.5px solid #0B5394}
.pill.fb{background:#fff4e5;color:#7a3e00;border:1.5px solid #b35400}
.chips span{display:inline-block;background:#fff;border:1.5px solid #0B5394;color:#0B2545;border-radius:999px;
 padding:5px 14px;margin:4px 6px 0 0;font-size:.85rem;font-weight:600}
.status{border-radius:12px;padding:10px 14px;font-weight:600;font-size:.9rem;margin:6px 0 10px}
.status.ok{background:#e8f5e9;color:#14501a;border:1.5px solid #2e7d32}
.status.bad{background:#ffebee;color:#8e1b1b;border:1.5px solid #c62828}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

WHO = {"pm2_5": ("PM2.5", 15, "🌫️"), "pm10": ("PM10", 45, "💨"), "nitrogen_dioxide": ("NO₂", 25, "🚗"),
       "ozone": ("O₃", 100, "☀️"), "carbon_monoxide": ("CO", 4000, "🏭"), "sulphur_dioxide": ("SO₂", 40, "🌋")}
CHIPS = {"General Public": ["😷 Mask if AQI > 150", "🪟 Ventilate at low-AQI hours"],
         "Asthma / Respiratory Sensitivity": ["💊 Keep inhaler handy", "🏠 Prefer indoor exercise"],
         "Outdoor Runner / Cyclist": ["🏃 Run in green window", "📉 Cut intensity if AQI > 100"],
         "Elderly / Children": ["🧒 Limit outdoor play", "🩺 Watch for cough/breathlessness"]}


def _api_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except Exception:
        return os.getenv("GEMINI_API_KEY")


@st.cache_data(ttl=1800, show_spinner=False)
def cached_air(city: str):
    return get_city_air_quality(city)


@st.cache_data(ttl=1800, show_spinner=False)
def cached_advice(city, persona, current_items, window, question):
    return generate_advice(_api_key(), city, persona, dict(current_items), window, question)


@st.cache_data(ttl=600, show_spinner=False)
def cached_check():
    return check_connection(_api_key())


def pollutant_cards(cur: dict) -> str:
    out = ['<div class="grid" role="list">']
    for key, (name, limit, icon) in WHO.items():
        val = cur.get(key)
        if val is None:
            continue
        ratio = val / limit
        colour = "#2e7d32" if ratio <= 1 else "#b35400" if ratio <= 2 else "#c62828"
        out.append(
            f'<div class="card" role="listitem"><span class="i" aria-hidden="true">{icon}</span>'
            f'<div class="n">{name}</div><div class="v">{val:g}</div>'
            f'<div class="u">µg/m³ · {ratio:.1f}× WHO limit</div>'
            f'<div class="bar"><i style="width:{min(ratio / 3, 1) * 100:.0f}%;background:{colour}"></i></div></div>')
    out.append("</div>")
    return "".join(out)


def trend_chart(series: dict, win) -> alt.Chart:
    df = pd.DataFrame({"Time": pd.to_datetime(series["time"]), "AQI": series["us_aqi"]})
    base = alt.Chart(df).encode(x=alt.X("Time:T", title="Local time", axis=alt.Axis(format="%H:%M")),
                                y=alt.Y("AQI:Q", title="US AQI"))
    area = base.mark_area(line={"color": "#0B5394", "strokeWidth": 3}, interpolate="monotone",
                          color=alt.Gradient(gradient="linear", stops=[
                              alt.GradientStop(color="#0B539455", offset=0),
                              alt.GradientStop(color="#0B539408", offset=1)], x1=1, x2=1, y1=1, y2=0))
    pts = base.mark_circle(size=55, color="#0B2545").encode(tooltip=["Time:T", "AQI:Q"])
    layers = [area, pts]
    if win:
        band = pd.DataFrame({"s": [pd.to_datetime(win[0])], "e": [pd.to_datetime(win[1])]})
        layers.insert(0, alt.Chart(band).mark_rect(color="#2e7d32", opacity=0.3).encode(x="s:T", x2="e:T"))
    return alt.layer(*layers).properties(height=320).configure_axis(labelFontSize=13, titleFontSize=14)


st.title("🌫️ Urban Air Quality Assistant")
st.caption("Live air quality · 24-hour outlook · personalised, AI-powered health advice")

with st.sidebar:
    st.header("Your details")
    city_in = st.text_input("City", value="Bengaluru", help="Type any city name.")
    persona = st.selectbox("Your profile", PERSONAS, help="Advice is tailored to this profile.")
    question_in = st.text_area("Ask a question (optional)", max_chars=300,
                               placeholder="Is it safe to jog at 7 AM?")
    st.button("Get air quality & advice", type="primary", width="stretch")
    st.subheader("AI status")
    ok, msg = cached_check()
    st.markdown(f'<div class="status {"ok" if ok else "bad"}" role="status">'
                f'{"🟢" if ok else "🔴"} Gemini ({MODEL}): {html.escape(msg)}</div>', unsafe_allow_html=True)
    if st.button("Re-test connection", width="stretch"):
        cached_check.clear()
        st.rerun()

city = sanitize_city(city_in)
try:
    with st.spinner("Fetching live air quality..."):
        data = cached_air(city)
except AQIError as exc:
    st.error(str(exc))
    st.stop()

loc, cur = data["location"], data["current"]
aqi = cur.get("us_aqi")
label, colour = aqi_category(aqi)
series = next_24h(data)
win = best_window(series["time"], series["us_aqi"], 2)
pos = min((aqi or 0) / 300, 1) * 100

st.markdown(
    f'<div class="hero" style="background:linear-gradient(135deg,{colour},#0B2545)">'
    f'<div><h2>📍 {html.escape(loc["name"])}, {html.escape(loc.get("country", ""))}</h2>'
    f'<p>Right now · {html.escape(str(cur.get("time", "")).replace("T", " "))}</p>'
    f'<span class="badge">{html.escape(label)}</span></div>'
    f'<div class="aqi" aria-label="US AQI {aqi}">{aqi if aqi is not None else "–"}<small>US AQI</small></div></div>'
    f'<div class="scale" aria-hidden="true"><b style="left:calc({pos:.1f}% - 5px)"></b></div>'
    f'<div class="scale-l" aria-hidden="true"><span>Good</span><span>Moderate</span><span>Sensitive</span>'
    f'<span>Unhealthy</span><span>Very unhealthy</span><span>Hazardous</span></div>',
    unsafe_allow_html=True)

st.subheader("Pollutants vs WHO guideline")
st.markdown(pollutant_cards(cur), unsafe_allow_html=True)

tab1, tab2 = st.tabs(["🤖 Personalised advice", "📈 Next 24 hours"])
with tab2:
    st.subheader("Hourly AQI outlook")
    if win:
        st.markdown(f'<div class="win">🌿 Best 2-hour window: {win[0][-5:]} – {win[1][-5:]} '
                    f'(avg AQI {win[2]}) — shaded green below</div>', unsafe_allow_html=True)
    st.altair_chart(trend_chart(series, win), width="stretch")
with tab1:
    st.subheader(f"Advice for: {persona}")
    key = {k: v for k, v in cur.items() if k != "interval"}
    with st.spinner("Generating advice..."):
        advice, source = cached_advice(loc["name"], persona, tuple(sorted(key.items())), win,
                                       sanitize_question(question_in))
    pill = "ai" if source == "Gemini" else "fb"
    st.markdown(f'<span class="pill {pill}">{"✨ Generated by Gemini" if pill == "ai" else "⚠️ Offline fallback (AI unavailable)"}</span>',
                unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(advice)
    st.markdown('<div class="chips">' + "".join(f"<span>{c}</span>" for c in CHIPS[persona]) + "</div>",
                unsafe_allow_html=True)
    if win:
        st.info(f"⏰ Safest time to go out: {win[0][-5:]} – {win[1][-5:]}")
st.caption("Informational only — not medical advice. Data: Open-Meteo · AI: Gemini 2.5 Flash")
