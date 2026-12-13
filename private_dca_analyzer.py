import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="Private DCA Zone Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

DEFAULT_TICKERS = [
    "SLNH", "NVDA", "NFLX", "AAPL", "MSFT", "TSLA", "AMZN", "META", "GOOGL",
    "ONDS", "EOSE", "ADBE", "AVGO", "CRM", "PEP", "INTC", "ORCL", "COIN",
    "SPY", "QQQ"
]

TICKER_NAMES = {
    "AAPL": "Apple Inc.", "MSFT": "Microsoft", "NVDA": "Nvidia", "GOOGL": "Alphabet",
    "AMZN": "Amazon", "META": "Meta Platforms", "AVGO": "Broadcom", "TSLA": "Tesla",
    "NFLX": "Netflix", "CRM": "Salesforce", "ADBE": "Adobe Inc.", "ORCL": "Oracle",
    "SLNH": "Soluna Holdings", "ONDS": "Ondas Inc.", "EOSE": "Eos Energy",
    "INTC": "Intel", "PEP": "PepsiCo", "COIN": "Coinbase", "MSTR": "MicroStrategy",
    "SPY": "S&P 500", "QQQ": "Nasdaq-100"
}

def get_zone(rsi, pct_from_high, above_sma200, above_sma50, volume_ratio):
    if pd.isna(rsi):
        return "1X Add / Hold", 1.0, "Hold"
    volume_boost = volume_ratio > 2.0 if pd.notna(volume_ratio) else False

    if rsi < 25 or pct_from_high < -55 or (rsi < 30 and volume_boost):
        return "4X Extreme Buy", 4.0, "Strong Buy"
    elif rsi < 35 or (pct_from_high < -35 and not above_sma200):
        return "3X Strong Buy", 3.0, "Buy"
    elif rsi < 45 or (not above_sma200 and pct_from_high < -15):
        return "2X Buy", 2.0, "Buy"
    elif rsi > 75 or (above_sma50 and above_sma200 and pct_from_high > -3):
        return "Strong Trim", 0.0, "Strong Trim"
    elif rsi > 65 or (above_sma200 and pct_from_high > -8):
        return "Light Trim", 0.5, "Light Trim"
    else:
        return "1X Add / Hold", 1.0, "Hold"

@st.cache_data(ttl=1800)
def analyze_tickers(tickers):
    if not tickers:
        return pd.DataFrame()
    data = yf.download(tickers, period="1y", group_by="ticker", auto_adjust=True, progress=False, threads=True)
    results = []
    for ticker in tickers:
        try:
            if isinstance(data.columns, pd.MultiIndex):
                if ticker not in data.columns.get_level_values(0):
                    continue
                df = data[ticker].dropna()
            else:
                df = data.dropna()
            if len(df) < 30:
                continue

            df = df.copy()
            df["SMA50"] = df["Close"].rolling(50).mean()
            df["SMA200"] = df["Close"].rolling(200).mean()
            df["High52w"] = df["Close"].rolling(252, min_periods=50).max()
            df["PctFromHigh"] = (df["Close"] / df["High52w"] - 1) * 100
            df["AvgVolume20"] = df["Volume"].rolling(20).mean()
            df["VolumeRatio"] = df["Volume"] / df["AvgVolume20"]

            delta = df["Close"].diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = (-delta.clip(upper=0)).rolling(14).mean()
            rs = gain / loss.replace(0, np.nan)
            df["RSI"] = 100 - (100 / (1 + rs))

            latest = df.iloc[-1]
            rsi = latest["RSI"]
            pct = latest["PctFromHigh"]
            vol_ratio = latest["VolumeRatio"]
            above200 = pd.notna(latest.get("SMA200")) and latest["Close"] > latest["SMA200"]
            above50 = pd.notna(latest.get("SMA50")) and latest["Close"] > latest["SMA50"]
            zone, mult, action = get_zone(rsi, pct, above200, above50, vol_ratio)

            # Insider activity (best effort)
            insider = "—"
            try:
                stock = yf.Ticker(ticker)
                ins = stock.insider_transactions
                if ins is not None and not ins.empty:
                    recent = ins.head(5)
                    buys = recent[recent["Transaction"].str.contains("Buy|Purchase", case=False, na=False)]
                    sells = recent[recent["Transaction"].str.contains("Sale|Sell", case=False, na=False)]
                    if len(buys) > len(sells):
                        insider = "Insider Buying"
                    elif len(sells) > len(buys):
                        insider = "Insider Selling"
            except:
                pass

            # News
            news_title = "—"
            try:
                news = yf.Ticker(ticker).news
                if news:
                    news_title = news[0].get("title", "—")[:80]
            except:
                pass

            results.append({
                "Ticker": ticker,
                "Company": TICKER_NAMES.get(ticker, ticker),
                "Last Close": round(latest["Close"], 2),
                "RSI": round(rsi, 1) if pd.notna(rsi) else None,
                "% From High": round(pct, 1) if pd.notna(pct) else None,
                "Volume Spike": "Yes" if pd.notna(vol_ratio) and vol_ratio > 2 else "No",
                "Zone": zone,
                "Action": action,
                "Multiplier": mult,
                "Insider": insider,
                "Latest News": news_title
            })
        except Exception:
            continue
    return pd.DataFrame(results)

if "watchlist" not in st.session_state:
    st.session_state.watchlist = DEFAULT_TICKERS.copy()

st.sidebar.title("📊 Private DCA Analyzer")
st.sidebar.caption("Personal use only · Educational")

page = st.sidebar.radio("Sections", ["My Watchlist", "Screener", "Alerts & Changes", "Chart Analysis", "Settings"])

baseline = st.sidebar.number_input("Monthly Baseline ($)", min_value=50, value=500, step=50)

new_ticker = st.sidebar.text_input("Add ticker", placeholder="e.g. AAPL").upper().strip()
if st.sidebar.button("Add to Watchlist") and new_ticker:
    if new_ticker not in st.session_state.watchlist:
        st.session_state.watchlist.append(new_ticker)
        st.rerun()

if st.sidebar.button("Reset to Default List"):
    st.session_state.watchlist = DEFAULT_TICKERS.copy()
    st.rerun()

df = analyze_tickers(st.session_state.watchlist)
if not df.empty:
    df["Suggested"] = (df["Multiplier"] * baseline).round(0).astype(int)

if page == "My Watchlist":
    st.title("My Private Watchlist")
    st.caption(f"Updated {datetime.now().strftime('%Y-%m-%d %H:%M')} · Personal analysis tool")

    if df.empty:
        st.warning("No data available. Add tickers in the sidebar.")
    else:
        buy_count = len(df[df["Multiplier"] >= 2])
        trim_count = len(df[df["Multiplier"] < 1])
        spike_count = len(df[df["Volume Spike"] == "Yes"])
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Stocks Tracked", len(df))
        c2.metric("In 2X–4X Zones", buy_count)
        c3.metric("Trim Zones", trim_count)
        c4.metric("Volume Spikes", spike_count)

        def zone_style(val):
            colors = {
                "4X Extreme Buy": "background-color: #8B5CF6; color: white",
                "3X Strong Buy": "background-color: #22C55E; color: white",
                "2X Buy": "background-color: #14B8A6; color: white",
                "1X Add / Hold": "background-color: #64748B; color: white",
                "Light Trim": "background-color: #F59E0B; color: black",
                "Strong Trim": "background-color: #EF4444; color: white"
            }
            return colors.get(val, "")

        display_cols = ["Ticker", "Company", "Last Close", "Zone", "Action", "Multiplier", "Suggested", "Volume Spike", "Insider", "RSI", "% From High"]
        st.dataframe(
            df[display_cols].style.map(zone_style, subset=["Zone"]),
            use_container_width=True,
            hide_index=True,
            height=550
        )
        st.info("Suggested amounts are multiples of your baseline based on current technical zone. For personal tracking only.")

elif page == "Screener":
    st.title("Zone Screener")
    if df.empty:
        st.warning("Add tickers first.")
    else:
        zone_options = sorted(df["Zone"].unique())
        selected = st.multiselect("Filter zones", zone_options, default=zone_options)
        action_filter = st.multiselect("Filter by Action", sorted(df["Action"].unique()), default=sorted(df["Action"].unique()))
        filtered = df.copy()
        if selected:
            filtered = filtered[filtered["Zone"].isin(selected)]
        if action_filter:
            filtered = filtered[filtered["Action"].isin(action_filter)]
        st.dataframe(filtered.sort_values("Multiplier", ascending=False), use_container_width=True, hide_index=True)

elif page == "Alerts & Changes":
    st.title("Alerts & Notable Activity")
    if df.empty:
        st.warning("No data.")
    else:
        st.subheader("Strong Buy Zones (3X–4X)")
        strong = df[df["Multiplier"] >= 3]
        if not strong.empty:
            st.dataframe(strong[["Ticker", "Company", "Zone", "Action", "Volume Spike", "Insider", "Latest News"]], use_container_width=True, hide_index=True)
        else:
            st.write("None currently.")

        st.subheader("Trim Zones")
        trims = df[df["Multiplier"] < 1]
        if not trims.empty:
            st.dataframe(trims[["Ticker", "Company", "Zone", "Action", "Latest News"]], use_container_width=True, hide_index=True)
        else:
            st.write("None currently.")

        st.subheader("Volume Spikes")
        spikes = df[df["Volume Spike"] == "Yes"]
        if not spikes.empty:
            st.dataframe(spikes[["Ticker", "Company", "Zone", "Volume Spike", "Latest News"]], use_container_width=True, hide_index=True)

elif page == "Chart Analysis":
    st.title("Chart Analysis")
    if df.empty:
        st.warning("No tickers available.")
    else:
        ticker = st.selectbox("Select stock", sorted(df["Ticker"].tolist()))
        hist = yf.download(ticker, period="1y", auto_adjust=True, progress=False)
        if not hist.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"], name="Price", line=dict(color="#2563EB")))
            fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(50).mean(), name="SMA 50", line=dict(dash="dash")))
            fig.add_trace(go.Scatter(x=hist.index, y=hist["Close"].rolling(200).mean(), name="SMA 200", line=dict(dash="dash", color="#DC2626")))
            fig.update_layout(title=f"{ticker} · 1-Year Chart", height=480, margin=dict(l=0, r=0, t=40, b=0))
            st.plotly_chart(fig, use_container_width=True)

            row = df[df["Ticker"] == ticker].iloc[0]
            st.success(f"**{row['Zone']}** · Action: **{row['Action']}** · Suggested this month: **${row['Suggested']:,.0f}**")
            if row["Latest News"] != "—":
                st.caption(f"Latest news: {row['Latest News']}")

else:
    st.title("About · Private Use")
    st.markdown("""
    ### Personal DCA Zone Analyzer
    Independent educational tool for personal stock analysis.

    **Features added:**
    - Zone-based buy / trim signals
    - Volume spike detection
    - Insider activity (best-effort free data)
    - Latest news headlines
    - Alerts & Changes view

    **Disclaimer**  
    For personal research and tracking only. Not financial advice.  
    Not a recommendation to buy or sell any security.  
    Data is delayed and incomplete. Always do your own research.
    """)

st.sidebar.markdown("---")
st.sidebar.caption(f"Tracking {len(st.session_state.watchlist)} tickers")

