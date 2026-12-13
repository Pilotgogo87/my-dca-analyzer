import time, streamlit as st, yfinance as yf, pandas as pd, plotly.graph_objects as go
st.set_page_config(page_title="DCA Zone Tool", layout="wide")
STARTERS = ["NVDA", "AAPL", "MSFT", "TSLA", "AMZN", "META", "GOOGL", "SPY", "QQQ"]

def classify_zone(rsi_val, drop_pct, above_200, above_50, vol_mult):
    if pd.isna(rsi_val): return "1X Hold", 1.0, "Hold"
    if rsi_val < 25 or drop_pct < -55 or (rsi_val < 30 and vol_mult > 2): return "4X Extreme", 4.0, "Strong Buy"
    if rsi_val < 35 or (drop_pct < -35 and not above_200): return "3X Strong", 3.0, "Buy"
    if rsi_val < 45 or (not above_200 and drop_pct < -15): return "2X Buy", 2.0, "Buy"
    if rsi_val > 75 or (above_50 and above_200 and drop_pct > -3): return "Strong Trim", 0.0, "Trim"
    return ("Light Trim", 0.5, "Trim") if (rsi_val > 65 or (above_200 and drop_pct > -8)) else ("1X Hold", 1.0, "Hold")
@st.cache_data(ttl=300)
def fetch_board(symbols):
    raw = yf.download(symbols, period="1y", group_by="ticker", auto_adjust=True, progress=False)
    out = []
    for s in symbols:
        sub = raw[s].dropna() if isinstance(raw.columns, pd.MultiIndex) and s in raw.columns.get_level_values(0) else raw.dropna()
        if len(sub) < 30: continue
        d = sub["Close"].diff()
        rsi = (100 - (100 / (1 + d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()))).iloc[-1]
        drop = (sub["Close"].iloc[-1] / sub["Close"].max() - 1) * 100
         z, m, act = classify_zone(rsi, drop, sub["Close"].iloc[-1] > sub["Close"].rolling(200).mean().iloc[-1], sub["Close"].iloc[-1] > sub["Close"].rolling(50).mean().iloc[-1], sub["Volume"].iloc[-1] / sub["Volume"].rolling(20).mean().iloc[-1])
        out.append({"Symbol": s, "Price": round(sub["Close"].iloc[-1], 2), "RSI": round(rsi, 1), "Drop%": round(drop, 1), "Zone": z, "Action": act, "Mult": m})
    return pd.DataFrame(out)

@st.cache_data(ttl=3600)
def fetch_intel(sym):
    tk = yf.Ticker(sym)
    ins = tk.insider_transactions.head(8) if tk.insider_transactions is not None else pd.DataFrame()
    news = []
    for item in (tk.news or [])[:6]:
        t = item.get("content", {}).get("title") or item.get("title", "")
        if t:
            tag = "🟢" if any(w in t.lower() for w in ["beat", "surge", "buy", "upgrade"]) else ("🔴" if any(w in t.lower() for w in ["miss", "drop", "sell", "downgrade"]) else "⚪")
            news.append(f"{tag} {t}")
    info = tk.info or {}
    cur, tgt = info.get("currentPrice"), info.get("targetMeanPrice")
    upside = f"{((tgt / cur) - 1) * 100:+.1f}%" if cur and tgt else "N/A"
    return ins, news, upside, tgt

saved = st.query_params.get("syms", "")
if "syms" not in st.session_state: st.session_state.syms = [x for x in saved.split(",") if x] or STARTERS.copy()
base = st.sidebar.number_input("Monthly Base ($)", 50, 10000, 500, 50)
add_s = st.sidebar.text_input("Add Symbol").upper().strip()
if st.sidebar.button("Add") and add_s and add_s not in st.session_state.syms:
    st.session_state.syms.append(add_s); st.query_params["syms"] = ",".join(st.session_state.syms); st.rerun()
if st.sidebar.button("Reset"): st.session_state.syms = STARTERS.copy(); st.query_params["syms"] = ",".join(STARTERS); st.rerun()
board = fetch_board(st.session_state.syms)
board["Suggested$"] = (board["Mult"] * base).astype(int)

palette = {"4X Extreme": "background-color:#8B5CF6;color:white", "3X Strong": "background-color:#22C55E;color:white", "2X Buy": "background-color:#14B8A6;color:white", "1X Hold": "background-color:#64748B;color:white", "Light Trim": "background-color:#F59E0B;color:black", "Strong Trim": "background-color:#EF4444;color:white"}
grid = st.dataframe(board.style.map(lambda v: palette.get(v, ""), subset=["Zone"]), on_select="rerun", selection_mode="single-row", use_container_width=True, hide_index=True)
picked = board.iloc[grid.selection.rows[0] if grid.selection.rows else 0]["Symbol"]
st.subheader(f"Deep Dive: {picked}")
h = yf.Ticker(picked).history(period="1y")
dh = h["Close"].diff()
rs_s = 100 - (100 / (1 + dh.clip(lower=0).ewm(alpha=1/14, adjust=False).mean() / (-dh.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()))
fig = go.Figure([go.Scatter(x=h.index, y=h["Close"], name="Price"), go.Scatter(x=h.index, y=h["Close"].rolling(200).mean(), name="SMA 200")])
for dt in rs_s[rs_s < 35].index: fig.add_vrect(x0=dt, x1=dt + pd.Timedelta(days=1), fillcolor="green", opacity=0.18, line_width=0)
for dt in rs_s[rs_s > 70].index: fig.add_vrect(x0=dt, x1=dt + pd.Timedelta(days=1), fillcolor="red", opacity=0.18, line_width=0)
st.plotly_chart(fig, use_container_width=True)
c1, c2 = st.columns(2); ins_df, headlines, upside, tgt = fetch_intel(picked)
st.metric("Analyst 1Y Expected Growth", upside, f"Target: ${tgt}" if tgt else None)
c1.dataframe(ins_df, use_container_width=True, hide_index=True)
for x in headlines: c2.write(x)
if st.sidebar.checkbox("Live 5m Refresh"): time.sleep(300); st.rerun()

c1.dataframe(ins_df, use_container_width=True, hide_index=True); [c2.write(x) for x in headlines]
if st.sidebar.checkbox("Live 5m Refresh"): time.sleep(300); st.rerun()
