import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(page_title="Daily Trading Terminal", layout="wide", page_icon="📈")

DEFAULT_TICKERS = [
    "SPY", "QQQ", "NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL", "TSLA",
    "AVGO", "AMD", "NFLX", "CRM", "ADBE", "ORCL", "INTC", "COIN", "MSTR",
    "PLTR", "SMCI", "ARM", "SLNH", "ONDS", "EOSE", "SOFI", "UBER", "BA", "GME", "AMC"
]

if "syms" not in st.session_state:
    st.session_state.syms = DEFAULT_TICKERS.copy()

st.sidebar.title("📈 Trading Control")
page = st.sidebar.radio("Navigation", ["📈 Daily Terminal", "📊 Charts", "⚙️ Settings"])
baseline = st.sidebar.number_input("Monthly Baseline ($)", 100, 20000, 500, 100)

def safe_download(ticker, period="1y", interval="1d"):
    try:
        df = yf.download(ticker, period=period, interval=interval, auto_adjust=True, progress=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna(subset=["Close"])
    except Exception:
        return None

def get_short_float(ticker):
    try:
        info = yf.Ticker(ticker).info
        sf = info.get("shortPercentOfFloat")
        return round(sf * 100, 1) if sf else None
    except Exception:
        return None

def calc_rsi(series, period=14):
    if len(series) < period + 2:
        return pd.Series(np.nan, index=series.index)
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

@st.cache_data(ttl=300)
def analyze(ticker):
    df = safe_download(ticker)
    if df is None or len(df) < 30:
        return None
    close = df["Close"]
    volume = df["Volume"]
    price = float(close.iloc[-1])
    rsi = calc_rsi(close).iloc[-1]
    high52 = close.rolling(252, min_periods=50).max().iloc[-1]
    pct_high = ((price / high52) - 1) * 100 if high52 and high52 > 0 else 0
    vol_ratio = float(volume.iloc[-1] / volume.rolling(20).mean().iloc[-1]) if volume.rolling(20).mean().iloc[-1] > 0 else 1
    short_float = get_short_float(ticker)

    score = 0
    if pd.notna(rsi):
        if rsi < 30: score += 2
        elif rsi < 40: score += 1
    if pct_high < -35: score += 2
    elif pct_high < -15: score += 1
    if vol_ratio > 1.8: score += 1
    if short_float and short_float > 15: score += 1   # short squeeze potential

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
        "% From High": round(pct_high, 1),
        "Vol x": round(vol_ratio, 1),
        "Short %": short_float,
        "Score": score,
        "Signal": signal,
        "Suggested": int(mult * baseline)
    }

if page == "📈 Daily Terminal":
    st.title("📈 Daily Trading Terminal")
    st.caption("Includes short interest · Personal use only · Not financial advice")

    results = [analyze(t) for t in st.session_state.syms]
    results = [r for r in results if r]

    if not results:
        st.error("No data loaded.")
    else:
        df = pd.DataFrame(results)
        st.dataframe(df.sort_values("Score", ascending=False), use_container_width=True, hide_index=True, height=520)

        high_short = df[df["Short %"].notna() & (df["Short %"] > 15)]
        if not high_short.empty:
            st.subheader("Potential Short Squeeze Candidates (Short % > 15)")
            st.dataframe(high_short[["Symbol", "Price", "Short %", "Signal", "Score"]], use_container_width=True, hide_index=True)

elif page == "📊 Charts":
    st.title("📊 Chart Analysis")
    ticker = st.selectbox("Ticker", st.session_state.syms)
    hist = safe_download(ticker)
    if hist is not None:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25])
        fig.add_trace(go.Candlestick(x=hist.index, open=hist["Open"], high=hist["High"], low=hist["Low"], close=hist["Close"]), row=1, col=1)
        fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(50).mean(), name="SMA50"), row=1, col=1)
        fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], opacity=0.6), row=2, col=1)
        fig.update_layout(height=640, xaxis_rangeslider_visible=False)
        st.plotly_chart(fig, use_container_width=True)

        info = analyze(ticker)
        if info:
            st.success(f"{info['Signal']} · Short Float: {info['Short %']}% · Suggested: ${info['Suggested']:,}")
    else:
        st.warning("No data for this ticker.")

else:
    st.title("⚙️ Settings")
    nt = st.text_input("Add ticker").upper().strip()
    if st.button("Add") and nt and nt not in st.session_state.syms:
        st.session_state.syms.append(nt)
        st.rerun()
    if st.button("Reset"):
        st.session_state.syms = DEFAULT_TICKERS.copy()
        st.rerun()
    st.write(", ".join(st.session_state.syms))

st.sidebar.caption("Not financial advice.")
