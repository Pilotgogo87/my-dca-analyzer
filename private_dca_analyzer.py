import time
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Private DCA Analyzer", layout="wide")

STARTERS = [
    "SLNH", "NVDA", "NFLX", "AAPL", "MSFT", "TSLA", "AMZN", "META", "GOOGL",
    "ONDS", "EOSE", "ADBE", "AVGO", "CRM", "PEP", "INTC", "ORCL", "COIN",
    "SPY", "QQQ"
]


def classify_zone(rsi_val, drop_pct, above_200, above_50, vol_mult):
    if pd.isna(rsi_val):
        return "1X Hold", 1.0, "Hold"
    if rsi_val < 25 or drop_pct < -55 or (rsi_val < 30 and vol_mult > 2.0):
        return "4X Extreme Buy", 4.0, "Strong Buy"
    if rsi_val < 35 or (drop_pct < -35 and not above_200):
        return "3X Strong Buy", 3.0, "Buy"
    if rsi_val < 45 or (not above_200 and drop_pct < -15):
        return "2X Buy", 2.0, "Buy"
    if rsi_val > 75 or (above_50 and above_200 and drop_pct > -3):
        return "Strong Trim", 0.0, "Strong Trim"
    if rsi_val > 65 or (above_200 and drop_pct > -8):
        return "Light Trim", 0.5, "Light Trim"
    return "1X Hold", 1.0, "Hold"


@st.cache_data(ttl=300)
def fetch_board(symbols):
    if not symbols:
        return pd.DataFrame()
    raw = yf.download(symbols, period="1y", group_by="ticker", auto_adjust=True, progress=False)
    out = []
    for s in symbols:
        try:
            if isinstance(raw.columns, pd.MultiIndex):
                if s not in raw.columns.get_level_values(0):
                    continue
                sub = raw[s].dropna()
            else:
                sub = raw.dropna()
            if len(sub) < 30:
                continue
            d = sub["Close"].diff()
            gain = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
            loss = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
            rsi = (100 - (100 / (1 + gain / loss))).iloc[-1]
            drop = (sub["Close"].iloc[-1] / sub["Close"].max() - 1) * 100
            above_200 = sub["Close"].iloc[-1] > sub["Close"].rolling(200).mean().iloc[-1]
            above_50 = sub["Close"].iloc[-1] > sub["Close"].rolling(50).mean().iloc[-1]
            vol_mult = sub["Volume"].iloc[-1] / sub["Volume"].rolling(20).mean().iloc[-1]
            z, m, act = classify_zone(rsi, drop, above_200, above_50, vol_mult)
            out.append({
                "Symbol": s,
                "Price": round(float(sub["Close"].iloc[-1]), 2),
                "RSI": round(float(rsi), 1),
                "Drop%": round(float(drop), 1),
                "Zone": z,
                "Action": act,
                "Mult": m
            })
        except Exception:
            continue
    return pd.DataFrame(out)


@st.cache_data(ttl=3600)
def fetch_intel(sym):
    tk = yf.Ticker(sym)
    try:
        ins = tk.insider_transactions.head(8) if tk.insider_transactions is not None else pd.DataFrame()
    except Exception:
        ins = pd.DataFrame()
    news = []
    try:
        for item in (tk.news or [])[:6]:
            t = item.get("content", {}).get("title") or item.get("title", "")
            if t:
                low = t.lower()
                if any(w in low for w in ["beat", "surge", "buy", "upgrade", "growth"]):
                    tag = "🟢"
                elif any(w in low for w in ["miss", "drop", "sell", "downgrade", "lawsuit"]):
                    tag = "🔴"
                else:
                    tag = "⚪"
                news.append(f"{tag} {t}")
    except Exception:
        pass
    try:
        info = tk.info or {}
        cur = info.get("currentPrice")
        tgt = info.get("targetMeanPrice")
        upside = f"{((tgt / cur) - 1) * 100:+.1f}%" if cur and tgt else "N/A"
    except Exception:
        tgt = None
        upside = "N/A"
    return ins, news, upside, tgt


saved = st.query_params.get("syms", "")
if "syms" not in st.session_state:
    st.session_state.syms = [x for x in saved.split(",") if x] or STARTERS.copy()

st.sidebar.title("📊 Private DCA Analyzer")
base = st.sidebar.number_input("Monthly Base ($)", min_value=50, max_value=10000, value=500, step=50)
add_s = st.sidebar.text_input("Add Symbol", placeholder="e.g. PLTR").upper().strip()

if st.sidebar.button("Add") and add_s:
    if add_s not in st.session_state.syms:
        st.session_state.syms.append(add_s)
        st.query_params["syms"] = ",".join(st.session_state.syms)
        st.rerun()

if st.sidebar.button("Reset"):
    st.session_state.syms = STARTERS.copy()
    st.query_params["syms"] = ",".join(STARTERS)
    st.rerun()

live_refresh = st.sidebar.checkbox("Live 5m Refresh")

st.title("My Private DCA Watchlist")
board = fetch_board(st.session_state.syms)

if board.empty:
    st.warning("No stock data loaded. Try clicking Reset in the sidebar.")
else:
    board["Suggested$"] = (board["Mult"] * base).astype(int)

    palette = {
        "4X Extreme Buy": "background-color: #8B5CF6; color: white",
        "3X Strong Buy": "background-color: #22C55E; color: white",
        "2X Buy": "background-color: #14B8A6; color: white",
        "1X Hold": "background-color: #64748B; color: white",
        "Light Trim": "background-color: #F59E0B; color: black",
        "Strong Trim": "background-color: #EF4444; color: white"
    }

    grid = st.dataframe(
        board.style.map(lambda v: palette.get(v, ""), subset=["Zone"]),
        on_select="rerun",
        selection_mode="single-row",
        use_container_width=True,
        hide_index=True
    )

    idx = grid.selection.rows[0] if grid.selection.rows else 0
    picked = board.iloc[idx]["Symbol"]
    picked_row = board.iloc[idx]

    st.divider()
    ins_df, headlines, upside, tgt = fetch_intel(picked)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Selected Stock", picked, f"${picked_row['Price']}")
    m2.metric("Current Zone", picked_row["Zone"], f"RSI: {picked_row['RSI']}")
    m3.metric("Suggested DCA", f"${picked_row['Suggested$']}", f"{picked_row['Mult']}x Base")
    m4.metric("1Y Expected Growth", upside, f"Target: ${tgt}" if tgt else "No target")

    h = yf.Ticker(picked).history(period="1y")
    if not h.empty:
        dh = h["Close"].diff()
        g_s = dh.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        l_s = (-dh.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rs_s = 100 - (100 / (1 + g_s / l_s))

        fig = go.Figure([
            go.Scatter(x=h.index, y=h["Close"], name="Price", line=dict(color="#2563EB", width=2)),
            go.Scatter(x=h.index, y=h["Close"].rolling(50).mean(), name="SMA 50", line=dict(dash="dot", color="#10B981")),
            go.Scatter(x=h.index, y=h["Close"].rolling(200).mean(), name="SMA 200", line=dict(dash="dash", color="#DC2626"))
        ])
        for dt in rs_s[rs_s < 35].index:
            fig.add_vrect(x0=dt, x1=dt + pd.Timedelta(days=1), fillcolor="#22C55E", opacity=0.18, line_width=0)
        for dt in rs_s[rs_s > 70].index:
            fig.add_vrect(x0=dt, x1=dt + pd.Timedelta(days=1), fillcolor="#EF4444", opacity=0.18, line_width=0)
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=20, b=0))
        st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Insider Transactions")
        if not ins_df.empty:
            st.dataframe(ins_df, use_container_width=True, hide_index=True)
        else:
            st.caption("No recent insider filings found.")
    with c2:
        st.subheader("Latest News & Sentiment")
        if headlines:
            for item in headlines:
                st.write(item)
        else:
            st.caption("No recent news headlines found.")

if live_refresh:
    time.sleep(300)
    st.rerun()
