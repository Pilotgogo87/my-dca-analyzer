import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(page_title="Daily Trading Terminal", layout="wide", page_icon="📈")

DEFAULT_TICKERS = [
    "SPY", "QQQ", "NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL", "TSLA",
    "AVGO", "AMD", "NFLX", "CRM", "ADBE", "ORCL", "INTC", "COIN", "MSTR",
    "PLTR", "SMCI", "SLNH", "ONDS", "EOSE", "SOFI", "UBER", "BA"
]

if "syms" not in st.session_state:
    st.session_state.syms = DEFAULT_TICKERS.copy()

st.sidebar.title("📈 Trading Control")
page = st.sidebar.radio("Navigation", ["📈 Daily Terminal", "📊 Chart Analysis", "⚙️ Settings"])
baseline = st.sidebar.number_input("Monthly Baseline ($)", 100, 10000, 500, 50)

def safe_download(ticker, period="1y", interval="1d"):
    try:
        df = yf.download(ticker, period=period, interval=interval, auto_adjust=True, progress=False)
        if df.empty:
            return None
        # Handle MultiIndex from yfinance
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna(subset=["Close"])
    except Exception:
        return None

def calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

@st.cache_data(ttl=300)
def analyze(ticker):
    df = safe_download(ticker)
    if df is None or len(df) < 30:
        return None
    close = df["Close"]
    volume = df["Volume"]
    rsi = calc_rsi(close).iloc[-1]
    sma50 = close.rolling(50).mean().iloc[-1]
    sma200 = close.rolling(200).mean().iloc[-1]
    high52 = close.rolling(252, min_periods=50).max().iloc[-1]
    price = close.iloc[-1]
    pct_from_high = ((price / high52) - 1) * 100 if high52 and high52 > 0 else 0
    vol_ratio = volume.iloc[-1] / volume.rolling(20).mean().iloc[-1] if volume.rolling(20).mean().iloc[-1] > 0 else 1

    score = 0
    if pd.notna(rsi):
        if rsi < 30: score += 2
        elif rsi < 40: score += 1
    if pct_from_high < -40: score += 2
    elif pct_from_high < -20: score += 1
    if vol_ratio > 2: score += 1
    if pd.notna(sma200) and price > sma200: score += 1

    if score >= 5:
        signal, mult = "STRONG BUY", 4.0
    elif score >= 3:
        signal, mult = "BUY", 2.0
    elif pd.notna(rsi) and rsi > 75:
        signal, mult = "STRONG TRIM", 0.0
    elif pd.notna(rsi) and rsi > 65:
        signal, mult = "LIGHT TRIM", 0.5
    else:
        signal, mult = "HOLD", 1.0

    return {
        "Symbol": ticker,
        "Price": round(price, 2),
        "RSI": round(rsi, 1) if pd.notna(rsi) else None,
        "% From High": round(pct_from_high, 1),
        "Vol Ratio": round(vol_ratio, 1),
        "Signal": signal,
        "Score": score,
        "Multiplier": mult,
        "Suggested": int(mult * baseline)
    }

if page == "📈 Daily Terminal":
    st.title("📈 Daily Trading Terminal")
    st.caption("Personal scanner · Not financial advice")

    results = []
    for t in st.session_state.syms:
        r = analyze(t)
        if r:
            results.append(r)

    if not results:
        st.error("Could not load data. Try again in a minute or reduce the number of tickers.")
    else:
        df = pd.DataFrame(results)
        st.dataframe(df.sort_values("Score", ascending=False), use_container_width=True, hide_index=True, height=500)

elif page == "📊 Chart Analysis":
    st.title("📊 Chart Analysis")
    ticker = st.selectbox("Select ticker", st.session_state.syms)
    hist = safe_download(ticker)
    if hist is not None and not hist.empty:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.04)
        fig.add_trace(go.Candlestick(
            x=hist.index, open=hist["Open"], high=hist["High"], low=hist["Low"], close=hist["Close"], name="Price"
        ), row=1, col=1)
        fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(50).mean(), name="SMA 50"), row=1, col=1)
        fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(200).mean(), name="SMA 200"), row=1, col=1)
        fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], name="Volume", opacity=0.6), row=2, col=1)
        fig.update_layout(height=650, xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)

        info = analyze(ticker)
        if info:
            st.success(f"**{info['Signal']}** · Score {info['Score']} · Suggested this month: **${info['Suggested']:,}**")
    else:
        st.warning("No chart data available for this ticker.")

else:
    st.title("⚙️ Settings")
    new_t = st.text_input("Add ticker").upper().strip()
    if st.button("Add to list") and new_t and new_t not in st.session_state.syms:
        st.session_state.syms.append(new_t)
        st.rerun()
    if st.button("Reset default list"):
        st.session_state.syms = DEFAULT_TICKERS.copy()
        st.rerun()
    st.write("Watchlist:", ", ".join(st.session_state.syms))

st.sidebar.caption("Educational tool only · Not financial advice")
