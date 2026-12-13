import time, streamlit as st, yfinance as yf, pandas as pd, plotly.graph_objects as go
import urllib.request
import xml.etree.ElementTree as ET

st.set_page_config(page_title="Daily Trading Terminal", layout="wide")
TICKERS = ["SLNH", "NVDA", "NFLX", "AAPL", "MSFT", "TSLA", "AMZN", "META", "GOOGL", "ONDS", "EOSE", "ADBE", "AVGO", "CRM", "PEP", "INTC", "ORCL", "COIN", "SPY", "QQQ"]
saved = st.query_params.get("syms", "")
if "syms" not in st.session_state: st.session_state.syms = [x for x in saved.split(",") if x] or TICKERS.copy()
add_s = st.sidebar.text_input("Add Symbol", placeholder="e.g. PLTR").upper().strip()
if st.sidebar.button("Add") and add_s and add_s not in st.session_state.syms: st.session_state.syms.append(add_s); st.query_params["syms"] = ",".join(st.session_state.syms); st.rerun()
if st.sidebar.button("Reset"): st.session_state.syms = TICKERS.copy(); st.query_params["syms"] = ",".join(TICKERS); st.rerun()
@st.cache_data(ttl=300)
def scan_daily(syms):
    raw = yf.download(syms, period="1y", group_by="ticker", auto_adjust=True, progress=False)
    return raw
raw_data = scan_daily(st.session_state.syms)
rows = []
for sym in st.session_state.syms:
    df_s = raw_data[sym].dropna() if isinstance(raw_data.columns, pd.MultiIndex) else raw_data.dropna()
    if len(df_s) > 25:
        d = df_s["Close"].diff()
        rsi = (100 - (100 / (1 + d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()))).iloc[-1]
        zone = "3X Buy" if rsi < 35 else ("2X Buy" if rsi < 45 else ("Trim" if rsi > 70 else "Hold"))
        rows.append({"Symbol": sym, "Price": float(df_s["Close"].iloc[-1]), "Chg%": float((df_s["Close"].iloc[-1]/df_s["Close"].iloc[-2]-1)*100), "RSI": float(rsi), "Vol": float(df_s["Volume"].iloc[-1]/df_s["Volume"].rolling(20).mean().iloc[-1]), "Zone": zone})

board = pd.DataFrame(rows)
grid = st.dataframe(board.style.format({"Price": "${:.2f}", "Chg%": "{:+.2f}%", "RSI": "{:.1f}", "Vol": "{:.1f}x"}), on_select="rerun", selection_mode="single-row", use_container_width=True, hide_index=True)
picked = board.iloc[grid.selection.rows[0] if grid.selection.rows else 0]["Symbol"]
@st.cache_data(ttl=900)
def fetch_intel(sym):
    tk = yf.Ticker(sym)
    ins = tk.insider_transactions.head(8) if tk.insider_transactions is not None else pd.DataFrame()
    raw_titles = [n.get("content", {}).get("title") or n.get("title", "") for n in (tk.news or [])[:8]]
    try:
        url = f"https://google.com{sym}+stock&hl=en-US&gl=US&ceid=US:en"
  url = f"https://google.com{sym}+stock&hl=en-US&gl=US&ceid=US:en"

        root = ET.fromstring(xml_data)
        for item in root.findall(".//item/title")[:8]:
            if item.text:
                raw_titles.append(item.text)
    except Exception:
        pass
    seen, catalysts, risks, neutral = set(), [], [], []
    bull_words = ["guidance", "contract", "order", "acquisition", "beat", "surge", "launch", "partnership", "upgrade", "growth", "100m", "million"]
    bear_words = ["offering", "dilution", "reverse split", "delisting", "miss", "drop", "lawsuit", "debt", "downgrade", "warning", "loss"]
    for t in raw_titles:
        clean = t.strip()
        if not clean or clean in seen:
            continue
        seen.add(clean)
        low = clean.lower()
        if any(w in low for w in bear_words):
            risks.append(f"🔴 {clean}")
        elif any(w in low for w in bull_words):
            catalysts.append(f"🟢 {clean}")
        else:
            neutral.append(f"⚪ {clean}")
    info = tk.info or {}
    cur, tgt = info.get("currentPrice"), info.get("targetMeanPrice")
    upside = f"{((tgt / cur) - 1) * 100:+.1f}%" if cur and tgt else "N/A"
    return ins, catalysts, risks, neutral, upside, tgt

    news = [n.get("content", {}).get("title") or n.get("title", "") for n in (tk.news or [])[:6]]
    info = tk.info or {}; cur, tgt = info.get("currentPrice"), info.get("targetMeanPrice")
    return ins, [x for x in news if x], f"{((tgt/cur)-1)*100:+.1f}%" if cur and tgt else "N/A", tgt

st.divider()
ins_df, catalysts, risks, neutral, upside, tgt = fetch_intel(picked)

h = yf.Ticker(picked).history(period="1y")

if not h.empty:
    tr = pd.concat([
        h["High"] - h["Low"],
        (h["High"] - h["Close"].shift()).abs(),
        (h["Low"] - h["Close"].shift()).abs()
    ], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Selected Stock", picked, f"${row['Price']:.2f} ({row['Chg%']:+.2f}%)")
    m2.metric("Signal Zone", row["Zone"], f"RSI: {row['RSI']:.1f}")
    m3.metric("14D ATR (Volatility)", f"${atr:.2f}", f"Rel Vol: {row['Vol']:.1f}x")
    m4.metric("1Y Expected Growth", upside, f"Target: ${tgt}" if tgt else "No target")

    dh = h["Close"].diff()
    rs_s = 100 - (100 / (1 + dh.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-dh.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()))

    fig = go.Figure([
        go.Candlestick(x=h.index, open=h["Open"], high=h["High"], low=h["Low"], close=h["Close"], name="Price"),
        go.Scatter(x=h.index, y=h["Close"].rolling(20).mean(), name="SMA 20", line=dict(color="#F59E0B", width=1.5)),
        go.Scatter(x=h.index, y=h["Close"].rolling(50).mean(), name="SMA 50", line=dict(color="#10B981", width=1.5)),
        go.Scatter(x=h.index, y=h["Close"].rolling(200).mean(), name="SMA 200", line=dict(color="#EF4444", width=1.5))
    ])
    for dt in rs_s[rs_s < 35].index:
        fig.add_vrect(x0=dt, x1=dt + pd.Timedelta(days=1), fillcolor="#22C55E", opacity=0.15, line_width=0)
    for dt in rs_s[rs_s > 70].index:
        fig.add_vrect(x0=dt, x1=dt + pd.Timedelta(days=1), fillcolor="#EF4444", opacity=0.15, line_width=0)
    fig.update_layout(height=450, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=20, b=0))
    st.plotly_chart(fig, use_container_width=True)
ins_df, catalysts, risks, neutral, upside, tgt = fetch_intel(picked)
st.subheader(f"🔮 What-If Scenario Simulator: {picked}")
w1, w2, w3 = st.columns(3)
shares_held = w1.number_input("Your Shares", min_value=0, value=1000, step=100)
what_if_pct = w2.slider("What-If Move (%) — e.g. +100% Guidance or -40% Dilution", -80, 300, 50, 5)
sim_price = row["Price"] * (1 + what_if_pct / 100)
sim_pnl = (sim_price - row["Price"]) * shares_held
w3.metric("Simulated Price", f"${sim_price:.2f} ({what_if_pct:+d}%)", f"P&L Impact: ${sim_pnl:+,.2f}")

c1, c2, c3 = st.columns(3)
with c1:
    st.subheader("🟢 Bullish Catalysts")
    for x in catalysts[:5]: st.write(x)
    if not catalysts: st.caption("No recent catalyst headlines.")
with c2:
    st.subheader("🔴 Risks & Red Flags")
    for x in risks[:5]: st.write(x)
    if not risks: st.caption("No dilution/risk flags detected.")
with c3:
    st.subheader("Insider Transactions")
    st.dataframe(ins_df, use_container_width=True, hide_index=True) if not ins_df.empty else st.caption("No recent insider filings.")

c1, c2 = st.columns(2)
with c1:
    st.subheader("Insider Transactions")
    if not ins_df.empty:
        st.dataframe(ins_df, use_container_width=True, hide_index=True)
    else:
        st.caption("No recent insider filings.")
with c2:
    st.subheader("Latest News & Sentiment")
    if headlines:
        for item in headlines:
            st.write(item)
    else:
        st.caption("No recent headlines.")
live_refresh = st.sidebar.checkbox("Live 5m Refresh")
if live_refresh:
    time.sleep(300)
    st.rerun()

