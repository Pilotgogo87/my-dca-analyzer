import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="Daily Trading Terminal", layout="wide")

TICKERS = [
    "SLNH", "NVDA", "NFLX", "AAPL", "MSFT", "TSLA", "AMZN", "META", "GOOGL",
    "ONDS", "EOSE", "ADBE", "AVGO", "CRM", "PEP", "INTC", "ORCL", "COIN",
    "SPY", "QQQ"
]

IBKR_DEFAULT = [
    {"Instrument": "NFLX Dec17'27 70 Call", "Ticker": "NFLX", "Type": "Option", "Qty": 1.0, "Avg_Price": 7.96, "Manual_Last": 7.95},
    {"Instrument": "GRAB Jan21'28 10 Call", "Ticker": "GRAB", "Type": "Option", "Qty": 2.0, "Avg_Price": 0.23, "Manual_Last": 0.04},
    {"Instrument": "XXI Jan15'27 10 Call", "Ticker": "XXI", "Type": "Option", "Qty": 4.0, "Avg_Price": 1.10, "Manual_Last": 0.00},
    {"Instrument": "BMXI", "Ticker": "BMXI", "Type": "Stock", "Qty": 1100.0, "Avg_Price": 0.03, "Manual_Last": 0.0082},
    {"Instrument": "ABTC1 Jan15'27 2.5 Call", "Ticker": "ABTC", "Type": "Option", "Qty": 2.0, "Avg_Price": 0.34, "Manual_Last": 0.00},
    {"Instrument": "ABTC1 Dec18'26 1 Call", "Ticker": "ABTC", "Type": "Option", "Qty": 10.0, "Avg_Price": 0.24, "Manual_Last": 0.00},
    {"Instrument": "BHLL", "Ticker": "BHLL", "Type": "Stock", "Qty": 2.0, "Avg_Price": 5.81, "Manual_Last": 1.10},
    {"Instrument": "ABTC1 Jan15'27 7.5 Call", "Ticker": "ABTC", "Type": "Option", "Qty": 15.0, "Avg_Price": 0.15, "Manual_Last": 0.00},
    {"Instrument": "BYND1 Jan21'28 1.5 Call", "Ticker": "BYND", "Type": "Option", "Qty": 2.0, "Avg_Price": 0.48, "Manual_Last": 0.05},
    {"Instrument": "20G", "Ticker": "20G", "Type": "Stock", "Qty": 200.0, "Avg_Price": 1.21, "Manual_Last": 1.162},
    {"Instrument": "CXM Dec17'27 12.5 Call", "Ticker": "CXM", "Type": "Option", "Qty": 4.0, "Avg_Price": 0.35, "Manual_Last": 0.15},
    {"Instrument": "CAN1 Jan21'28 1 Call", "Ticker": "CAN", "Type": "Option", "Qty": 2.0, "Avg_Price": 0.31, "Manual_Last": 0.05},
    {"Instrument": "SOUN Jan19'29 3 Call", "Ticker": "SOUN", "Type": "Option", "Qty": 2.0, "Avg_Price": 1.30, "Manual_Last": 1.18},
    {"Instrument": "NAUT Mar19'27 2.5 Call", "Ticker": "NAUT", "Type": "Option", "Qty": 1.0, "Avg_Price": 0.75, "Manual_Last": 0.44},
    {"Instrument": "ONDS Jan21'28 7 Call", "Ticker": "ONDS", "Type": "Option", "Qty": 2.0, "Avg_Price": 1.03, "Manual_Last": 0.86},
    {"Instrument": "NEE Jan21'28 140 Call", "Ticker": "NEE", "Type": "Option", "Qty": 2.0, "Avg_Price": 1.89, "Manual_Last": 0.27},
    {"Instrument": "BURU", "Ticker": "BURU", "Type": "Stock", "Qty": 5000.0, "Avg_Price": 0.62, "Manual_Last": 0.05},
    {"Instrument": "ABTC", "Ticker": "ABTC", "Type": "Stock", "Qty": 100.0, "Avg_Price": 14.27, "Manual_Last": 4.38},
    {"Instrument": "CHR", "Ticker": "CHR", "Type": "Stock", "Qty": 26.6667, "Avg_Price": 13.42, "Manual_Last": 1.24},
    {"Instrument": "CYPH", "Ticker": "CYPH", "Type": "Stock", "Qty": 12.0, "Avg_Price": 20.32, "Manual_Last": 10.17},
    {"Instrument": "DARE", "Ticker": "DARE", "Type": "Stock", "Qty": 500.0, "Avg_Price": 0.43, "Manual_Last": 0.3658},
    {"Instrument": "EOSE", "Ticker": "EOSE", "Type": "Stock", "Qty": 100.0, "Avg_Price": 1.76, "Manual_Last": 1.33},
    {"Instrument": "FJET", "Ticker": "FJET", "Type": "Stock", "Qty": 20.0, "Avg_Price": 19.23, "Manual_Last": 0.52},
    {"Instrument": "FWDI", "Ticker": "FWDI", "Type": "Stock", "Qty": 100.0, "Avg_Price": 3.40, "Manual_Last": 2.71},
    {"Instrument": "KEEL", "Ticker": "KEEL", "Type": "Stock", "Qty": 50.0, "Avg_Price": 1.63, "Manual_Last": 1.28},
    {"Instrument": "MSTU", "Ticker": "MSTU", "Type": "Stock", "Qty": 100.0, "Avg_Price": 5.65, "Manual_Last": 5.05},
    {"Instrument": "NFE", "Ticker": "NFE", "Type": "Stock", "Qty": 2.0, "Avg_Price": 54.67, "Manual_Last": 4.48},
    {"Instrument": "SLNH", "Ticker": "SLNH", "Type": "Stock", "Qty": 4000.0, "Avg_Price": 0.34, "Manual_Last": 0.2994}
]

saved = st.query_params.get("syms", "")
if "syms" not in st.session_state:
    st.session_state.syms = [x for x in saved.split(",") if x] or TICKERS.copy()

if "ibkr_df" not in st.session_state:
    st.session_state.ibkr_df = pd.DataFrame(IBKR_DEFAULT)

def load_trades():
    raw_t = st.query_params.get("trades", "")
    out = []
    for item in raw_t.split(";"):
        parts = item.split(":")
        if len(parts) == 4:
            try:
                out.append({"Symbol": parts[0], "Shares": int(parts[1]), "Entry": float(parts[2]), "Stop": float(parts[3])})
            except Exception:
                pass
    return out

def save_trades(trades_list):
    if trades_list:
        st.query_params["trades"] = ";".join(f"{t['Symbol']}:{t['Shares']}:{t['Entry']}:{t['Stop']}" for t in trades_list)
    elif "trades" in st.query_params:
        del st.query_params["trades"]

if "trades" not in st.session_state:
    st.session_state.trades = load_trades()

st.sidebar.title("📈 Trading Control")
nav_page = st.sidebar.radio("Navigation", ["📈 Daily Trading Terminal", "💼 My Real Portfolio (IBKR)", "🚀 Momentum & 0DTE Scalper"])

st.sidebar.divider()

include_prepost = st.sidebar.checkbox("Pre / After-Hours Prices", value=True)
refresh_opt = st.sidebar.selectbox(
    "Auto-Update Speed",
    ["Manual Only", "Every 3 min", "Every 5 min", "Every 10 min", "Every 30 min", "Every 1H", "Every 4H", "Every 6H", "Every 12H"]
)
refresh_map = {
    "Manual Only": 0, "Every 3 min": 180, "Every 5 min": 300, "Every 10 min": 600,
    "Every 30 min": 1800, "Every 1H": 3600, "Every 4H": 14400, "Every 6H": 21600, "Every 12H": 43200
}

def calc_rsi(series, period=14):
    d = series.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - (100 / (1 + gain / loss))
   FH_KEY = st.secrets.get("FINNHUB_KEY", "")

@st.cache_data(ttl=20)
def fh_quote(sym):
    if not FH_KEY or not sym or sym.startswith("^"):
        return None
    try:
        base = "https://" + "finnhub.io/api/v1/quote?symbol="
        data = pd.io.json.loads(urllib.request.urlopen(base + sym + "&token=" + FH_KEY, timeout=3).read().decode("utf-8"))
        c = float(data.get("c") or 0)
        dp = float(data.get("dp") or 0)
        return (c, dp) if c > 0 else None
    except Exception:
        return None


@st.cache_data(ttl=180)
def get_market_pulse():
    pulse = {}
    for sym in ["SPY", "QQQ", "^VIX"]:
        try:
            hist = yf.Ticker(sym).history(period="5d")
            if len(hist) >= 2:
                px = float(hist["Close"].iloc[-1])
                chg = ((px / float(hist["Close"].iloc[-2])) - 1) * 100
                pulse[sym] = (px, chg)
        except Exception:
            pass
    return pulse

@st.cache_data(ttl=180)
def scan_daily(syms, prepost=True):
    if not syms:
        return pd.DataFrame(), pd.DataFrame()
    d1 = yf.download(syms, period="1y", group_by="ticker", auto_adjust=True, progress=False)
    h1 = yf.download(syms, period="1mo", interval="1h", prepost=prepost, group_by="ticker", auto_adjust=True, progress=False)
    return d1, h1

@st.cache_data(ttl=300)
def fetch_live_quotes(tickers_tuple):
    quotes = {}
    t_list = [t for t in tickers_tuple if t]
    if not t_list:
        return quotes
    f FH_KEY:
        for t in t_list[:25]:
            q = fh_quote(t)
            if q:
                quotes[t] = q
        if len(quotes) == len(t_list):
            return quotes

    try:
        data = yf.download(t_list, period="5d", group_by="ticker", auto_adjust=True, progress=False)
        for t in t_list:
            try:
                sub = data[t].dropna() if isinstance(data.columns, pd.MultiIndex) else data.dropna()
                if len(sub) >= 2:
                    last_p = float(sub["Close"].iloc[-1])
                    prev_p = float(sub["Close"].iloc[-2])
                    quotes[t] = (last_p, ((last_p / prev_p) - 1) * 100)
                elif len(sub) == 1:
                    quotes[t] = (float(sub["Close"].iloc[-1]), 0.0)
            except Exception:
                pass
    except Exception:
        pas
