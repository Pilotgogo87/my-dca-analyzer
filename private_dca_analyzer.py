import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="Daily Trading Terminal", layout="wide", page_icon="📈")

# Expanded professional watchlist
DEFAULT_TICKERS = [
    "SPY", "QQQ", "IWM", "DIA", "NVDA", "AAPL", "MSFT", "AMZN", "META", "GOOGL",
    "TSLA", "AVGO", "AMD", "NFLX", "CRM", "ADBE", "ORCL", "INTC", "COIN", "MSTR",
    "PLTR", "SMCI", "ARM", "SLNH", "ONDS", "EOSE", "SOFI", "RIVN", "UBER", "BA"
]

IBKR_DEFAULT = [
    {"Instrument": "NFLX Dec17'27 70 Call", "Ticker": "NFLX", "Type": "Option", "Qty": 1.0, "Avg_Price": 7.96, "Manual_Last": 7.95},
    {"Instrument": "ONDS Jan21'28 7 Call", "Ticker": "ONDS", "Type": "Option", "Qty": 2.0, "Avg_Price": 1.03, "Manual_Last": 0.86},
    {"Instrument": "EOSE", "Ticker": "EOSE", "Type": "Stock", "Qty": 100.0, "Avg_Price": 1.76, "Manual_Last": 1.33},
    {"Instrument": "SLNH", "Ticker": "SLNH", "Type": "Stock", "Qty": 4000.0, "Avg_Price": 0.34, "Manual_Last": 0.2994}
]

if "syms" not in st.session_state:
    st.session_state.syms = DEFAULT_TICKERS.copy()
if "ibkr_df" not in st.session_state:
    st.session_state.ibkr_df = pd.DataFrame(IBKR_DEFAULT)
if "trades" not in st.session_state:
    st.session_state.trades = []

st.sidebar.title("📈 Trading Control")
nav_page = st.sidebar.radio("Navigation", ["📈 Daily Trading Terminal", "💼 My Real Portfolio (IBKR)", "⚙️ Settings"])

include_prepost = st.sidebar.checkbox("Include Pre/After Hours", value=True)
baseline = st.sidebar.number_input("Monthly Baseline ($)", 100, 10000, 500, 100)

def calc_rsi(series, period=14):
    if len(series) < period + 1:
        return pd.Series([np.nan] * len(series), index=series.index)
    d = series.diff()
    gain = d.clip(lower=0).ewm(alpha=1/period, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1/period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

@st.cache_data(ttl=300)
def get_price_data(ticker, period="1y", interval="1d"):
    try:
        df = yf.download(ticker, period=period, interval=interval, auto_adjust=True, progress=False, prepost=include_prepost)
        if df.empty or len(df) < 10:
            return None
        return df
    except:
        return None

@st.cache_data(ttl=600)
def get_intel(sym):
    try:
        tk = yf.Ticker(sym)
        info = tk.info or {}
        news = []
        for n in (tk.news or [])[:6]:
            title = n.get("title") or n.get("content", {}).get("title", "")
            if title:
                news.append(title[:100])
        insider = "—"
        try:
            ins = tk.insider_transactions
            if ins is not None and not ins.empty:
                recent = ins.head(3)
                if "Buy" in str(recent["Transaction"].values):
                    insider = "Insider Buying"
                elif "Sale" in str(recent["Transaction"].values):
                    insider = "Insider Selling"
        except:
            pass
        return news, insider, info.get("targetMeanPrice"), info.get("recommendationKey", "—")
    except:
        return [], "—", None, "—"

def analyze_symbol(sym):
    df = get_price_data(sym)
    if df is None or df.empty:
        return None
    c = df["Close"]
    v = df["Volume"]
    rsi = calc_rsi(c).iloc[-1]
    sma50 = c.rolling(50).mean().iloc[-1]
    sma200 = c.rolling(200).mean().iloc[-1]
    high52 = c.rolling(252, min_periods=50).max().iloc[-1]
    pct_high = (c.iloc[-1] / high52 - 1) * 100 if high52 else 0
    vol_ratio = v.iloc[-1] / v.rolling(20).mean().iloc[-1] if v.rolling(20).mean().iloc[-1] > 0 else 1
    macd = c.ewm(span=12).mean() - c.ewm(span=26).mean()
    macd_sig = macd.ewm(span=9).mean()
    macd_bull = macd.iloc[-1] > macd_sig.iloc[-1]

    score = 0
    if rsi < 35: score += 2
    elif rsi < 45: score += 1
    if pct_high < -30: score += 2
    elif pct_high < -15: score += 1
    if vol_ratio > 1.8: score += 1
    if macd_bull: score += 1
    if c.iloc[-1] > sma200: score += 1

    if score >= 6:
        signal, mult = "STRONG BUY", 4.0
    elif score >= 4:
        signal, mult = "BUY", 2.5
    elif rsi > 75:
        signal, mult = "SELL / TRIM", 0.0
    elif rsi > 65:
        signal, mult = "LIGHT TRIM", 0.5
    else:
        signal, mult = "HOLD", 1.0

    news, insider, target, rec = get_intel(sym)
    return {
        "Symbol": sym,
        "Price": round(c.iloc[-1], 2),
        "RSI": round(rsi, 1) if pd.notna(rsi) else None,
        "% From High": round(pct_high, 1),
        "Vol Ratio": round(vol_ratio, 1),
        "Signal": signal,
        "Score": score,
        "Multiplier": mult,
        "Insider": insider,
        "Target": target,
        "News": news[0] if news else "—"
    }

if nav_page == "📈 Daily Trading Terminal":
    st.title("📈 Daily Trading Terminal")
    st.caption("Professional personal scanner · Educational use only")

    with st.spinner("Scanning watchlist..."):
        results = []
        for s in st.session_state.syms[:25]:  # limit to avoid rate limits
            r = analyze_symbol(s)
            if r:
                results.append(r)
        board = pd.DataFrame(results)

    if board.empty:
        st.warning("No data loaded. Try refreshing or reducing tickers.")
    else:
        board["Suggested"] = (board["Multiplier"] * baseline).round(0)
        st.dataframe(
            board.sort_values("Score", ascending=False),
            use_container_width=True,
            hide_index=True,
            height=500
        )

        picked = st.selectbox("Inspect symbol", board["Symbol"].tolist())
        row = board[board["Symbol"] == picked].iloc[0]
        st.success(f"**{picked}** — {row['Signal']} (Score {row['Score']}/7) · Suggested: ${row['Suggested']:,.0f}")

        hist = get_price_data(picked)
        if hist is not None:
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.7, 0.3], vertical_spacing=0.05)
            fig.add_trace(go.Candlestick(x=hist.index, open=hist["Open"], high=hist["High"], low=hist["Low"], close=hist["Close"], name="Price"), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(50).mean(), name="SMA50"), row=1, col=1)
            fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(200).mean(), name="SMA200"), row=1, col=1)
            fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], name="Volume", opacity=0.5), row=2, col=1)
            fig.update_layout(height=600, xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)

elif nav_page == "💼 My Real Portfolio (IBKR)":
    st.title("💼 Portfolio Tracker")
    edited = st.data_editor(st.session_state.ibkr_df, num_rows="dynamic", use_container_width=True)
    st.session_state.ibkr_df = edited
    st.info("Edit your positions above. Live P&L requires market data.")

else:
    st.title("⚙️ Settings")
    new = st.text_input("Add ticker").upper().strip()
    if st.button("Add") and new and new not in st.session_state.syms:
        st.session_state.syms.append(new)
        st.rerun()
    if st.button("Reset to default list"):
        st.session_state.syms = DEFAULT_TICKERS.copy()
        st.rerun()
    st.write("Current watchlist:", ", ".join(st.session_state.syms))

st.sidebar.caption("Not financial advice. For personal research only.")
