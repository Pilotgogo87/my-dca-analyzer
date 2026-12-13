import time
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

saved = st.query_params.get("syms", "")
if "syms" not in st.session_state:
    st.session_state.syms = [x for x in saved.split(",") if x] or TICKERS.copy()

if "trades" not in st.session_state:
    st.session_state.trades = []

st.sidebar.title("📈 Daily Trading Terminal")
add_s = st.sidebar.text_input("Add Symbol", placeholder="e.g. BURU").upper().strip()

if st.sidebar.button("Add") and add_s:
    if add_s not in st.session_state.syms:
        st.session_state.syms.append(add_s)
        st.query_params["syms"] = ",".join(st.session_state.syms)
        st.rerun()

if st.session_state.syms:
    rem_s = st.sidebar.selectbox("Remove Symbol", st.session_state.syms)
    if st.sidebar.button("Remove Selected") and rem_s in st.session_state.syms:
        st.session_state.syms.remove(rem_s)
        st.query_params["syms"] = ",".join(st.session_state.syms)
        st.rerun()

if st.sidebar.button("Reset Default List"):
    st.session_state.syms = TICKERS.copy()
    st.query_params["syms"] = ",".join(TICKERS)
    st.rerun()

st.sidebar.divider()
include_prepost = st.sidebar.checkbox("Include Pre/After-Hours", value=True)
live_refresh = st.sidebar.checkbox("Live 5m Refresh")

def calc_rsi(series, period=14):
    d = series.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - (100 / (1 + gain / loss))

@st.cache_data(ttl=300)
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

@st.cache_data(ttl=300)
def scan_daily(syms, prepost=True):
    if not syms:
        return pd.DataFrame(), pd.DataFrame()
    d1 = yf.download(syms, period="1y", group_by="ticker", auto_adjust=True, progress=False)
    h1 = yf.download(syms, period="1mo", interval="1h", prepost=prepost, group_by="ticker", auto_adjust=True, progress=False)
    return d1, h1

@st.cache_data(ttl=900)
def fetch_intel(sym):
    tk = yf.Ticker(sym)
    try:
        ins = tk.insider_transactions.head(8) if tk.insider_transactions is not None else pd.DataFrame()
    except Exception:
        ins = pd.DataFrame()

    raw_items = []
    try:
        for n in (tk.news or [])[:8]:
            c_obj = n.get("content", {})
            title = c_obj.get("title") or n.get("title", "")
            link = (c_obj.get("canonicalUrl") or {}).get("url") or (c_obj.get("clickThroughUrl") or {}).get("url") or n.get("link", "")
            if title:
                raw_items.append((title, link))
    except Exception:
        pass

    try:
        rss_url = "https://" + "https://google.com" + sym + "+stock&hl=en-US&gl=US&ceid=US:en"
        xml_data = urllib.request.urlopen(rss_url, timeout=5).read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:8]:
            t_txt = item.findtext("title") or ""
            l_txt = item.findtext("link") or ""
            if t_txt:
                raw_items.append((t_txt, l_txt))
    except Exception:
        pass

    seen, catalysts, risks = set(), [], []
    bull_words = ["guidance", "contract", "order", "acquisition", "beat", "surge", "launch", "partnership", "upgrade", "growth", "100m", "million"]
    bear_words = ["offering", "dilution", "reverse split", "delisting", "miss", "drop", "lawsuit", "debt", "downgrade", "warning", "loss"]

    for title, link in raw_items:
        clean = title.strip().replace("[", "(").replace("]", ")")
        if not clean or clean in seen:
            continue
        seen.add(clean)
        label = f"[{clean}]({link})" if link else clean
        low = clean.lower()
        if any(w in low for w in bear_words):
            risks.append(f"🔴 {label}")
        elif any(w in low for w in bull_words):
            catalysts.append(f"🟢 {label}")

    try:
        info = tk.info or {}
        cur, tgt = info.get("currentPrice"), info.get("targetMeanPrice")
        upside = f"{((tgt / cur) - 1) * 100:+.1f}%" if cur and tgt else "N/A"
        sf = info.get("shortPercentOfFloat")
        short_str = f"{sf * 100:.1f}%" if sf else "N/A"
    except Exception:
        tgt, upside, short_str = None, "N/A", "N/A"

    try:
        cal = tk.calendar
        earn_dt = str(cal.get("Earnings Date", ["N/A"])[0])[:10] if isinstance(cal, dict) else "N/A"
    except Exception:
        earn_dt = "N/A"

    return ins, catalysts, risks, upside, tgt, short_str, earn_dt

st.title("My Daily Trading Watchlist")

pulse = get_market_pulse()
spy_chg = pulse.get("SPY", (0.0, 0.0))[1]
mp1, mp2, mp3, mp4 = st.columns(4)
if "SPY" in pulse:
    mp1.metric("S&P 500 (SPY)", f"${pulse['SPY'][0]:.2f}", f"{pulse['SPY'][1]:+.2f}%")
if "QQQ" in pulse:
    mp2.metric("Nasdaq 100 (QQQ)", f"${pulse['QQQ'][0]:.2f}", f"{pulse['QQQ'][1]:+.2f}%")
if "^VIX" in pulse:
    mp3.metric("Volatility (VIX)", f"{pulse['^VIX'][0]:.2f}", f"{pulse['^VIX'][1]:+.2f}%", delta_color="inverse")
regime = "🟢 Risk-On (Bullish)" if spy_chg > 0.25 else ("🔴 Risk-Off (Bearish)" if spy_chg < -0.25 else "⚪ Chop / Neutral")
mp4.metric("Market Regime", regime, f"SPY Benchmark: {spy_chg:+.2f}%")

raw_data, raw_1h = scan_daily(st.session_state.syms, include_prepost)

rows = []
price_map = {}
for sym in st.session_state.syms:
    try:
        df_s = raw_data[sym].dropna() if isinstance(raw_data.columns, pd.MultiIndex) else raw_data.dropna()
        if len(df_s) <= 35:
            continue
        c = df_s["Close"]
        rsi_1d = float(calc_rsi(c).iloc[-1])
        live_px = float(c.iloc[-1])
        prev_px = float(c.iloc[-2])
        rsi_1h = float("nan")

        try:
            df_h = raw_1h[sym].dropna() if isinstance(raw_1h.columns, pd.MultiIndex) else raw_1h.dropna()
            if len(df_h) > 15:
                rsi_1h = float(calc_rsi(df_h["Close"]).iloc[-1])
                if include_prepost:
                    live_px = float(df_h["Close"].iloc[-1])
                    if df_h.index[-1].date() > df_s.index[-1].date():
                        prev_px = float(c.iloc[-1])
        except Exception:
            pass

        price_map[sym] = live_px
        chg_pct = ((live_px / prev_px) - 1) * 100
        vs_spy = chg_pct - spy_chg
        macd = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
        macd_bull = bool(macd.iloc[-1] > macd.ewm(span=9, adjust=False).mean().iloc[-1])
        bb_low = float(c.rolling(20).mean().iloc[-1] - 2 * c.rolling(20).std().iloc[-1])
        vol = float(df_s["Volume"].iloc[-1] / df_s["Volume"].rolling(20).mean().iloc[-1])

        score = sum([rsi_1d < 40, macd_bull, live_px <= bb_low * 1.02, vol > 1.5, live_px > float(c.rolling(200).mean().iloc[-1])])
        zone = "4X Strong Buy" if score >= 4 else ("3X Buy" if score == 3 else ("Trim" if rsi_1d > 70 else "Hold"))

        rows.append({
            "Symbol": sym,
            "Price": live_px,
            "Chg%": chg_pct,
            "vs SPY": vs_spy,
            "1D RSI": rsi_1d,
            "1H RSI": rsi_1h,
            "Vol": vol,
            "Score": score,
            "Setup": f"{score}/5 ★",
            "Zone": zone
        })
    except Exception:
        continue

if not rows:
    st.warning("No stock data loaded. Click Reset Default List in the sidebar.")
else:
    full_board = pd.DataFrame(rows)
    flt = st.radio(
        "Quick Watchlist Filter",
        ["All Stocks", "Buy Setups (3/5+ ★)", "Volume Spikes (>1.5x)", "Outperforming SPY"],
        horizontal=True
    )

    if flt == "Buy Setups (3/5+ ★)":
        board = full_board[full_board["Score"] >= 3].reset_index(drop=True)
    elif flt == "Volume Spikes (>1.5x)":
        board = full_board[full_board["Vol"] > 1.5].reset_index(drop=True)
    elif flt == "Outperforming SPY":
        board = full_board[full_board["vs SPY"] > 0].reset_index(drop=True)
    else:
        board = full_board.copy()

    if board.empty:
        st.info("No stocks currently match this filter. Showing all stocks instead.")
        board = full_board.copy()

    display_board = board.drop(columns=["Score"])
    palette = {
        "4X Strong Buy": "background-color:#8B5CF6;color:white",
        "3X Buy": "background-color:#22C55E;color:white",
        "Hold": "background-color:#374151;color:white",
        "Trim": "background-color:#EF4444;color:white"
    }

    grid = st.dataframe(
        display_board.style
        .map(lambda v: palette.get(v, ""), subset=["Zone"])
        .format({"Price": "${:.2f}", "Chg%": "{:+.2f}%", "vs SPY": "{:+.2f}%", "1D RSI": "{:.1f}", "1H RSI": "{:.1f}", "Vol": "{:.1f}x"}, na_rep="—"),
        on_select="rerun",
        selection_mode="single-row",
        use_container_width=True,
        hide_index=True,
        height=460
    )

    idx = grid.selection.rows[0] if grid.selection.rows else 0
    picked = board.iloc[idx]["Symbol"]
    row = board.iloc[idx]

    st.divider()
    ins_df, catalysts, risks, upside, tgt, short_str, earn_dt = fetch_intel(picked)
    tf = st.radio("Chart Timeframe", ["1D (1 Year)", "1H (1 Month)", "15m (5 Days)"], horizontal=True)
    if tf.startswith("15m"):
        h = yf.Ticker(picked).history(period="5d", interval="15m", prepost=include_prepost)
    elif tf.startswith("1H"):
        h = yf.Ticker(picked).history(period="1mo", interval="1h", prepost=include_prepost)
    else:
        h = yf.Ticker(picked).history(period="1y", interval="1d")

    if not h.empty:
        tr = pd.concat([h["High"] - h["Low"], (h["High"] - h["Close"].shift()).abs(), (h["Low"] - h["Close"].shift()).abs()], axis=1).max(axis=1)
        atr = float(tr.rolling(14).mean().iloc[-1])
        stop_px = max(0.01, row["Price"] - 1.5 * atr)
        target_px = row["Price"] + 3.0 * atr

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Selected / Setup", f"{picked} ({row['Setup']})", f"${row['Price']:.2f} ({row['Chg%']:+.2f}%)")
        m2.metric("Stop-Loss (-1.5 ATR)", f"${stop_px:.2f}", f"ATR: ${atr:.2f}")
        m3.metric("Target (+3.0 ATR)", f"${target_px:.2f}", "1:2 Risk/Reward")
        m4.metric("Short Float / Earnings", short_str, f"Next Earn: {earn_dt}")
        m5.metric("1Y Analyst Target", upside, f"Target: ${tgt}" if tgt else "No target")

        t1, t2, t3, t4 = st.columns(4)
        show_vwap = t1.checkbox("Show VWAP", value=True)
        show_bb = t2.checkbox("Show Bollinger Bands", value=True)
        show_sr = t3.checkbox("Show Support & Resistance", value=True)
        show_sma = t4.checkbox("Show SMA 20 / 50 / 200", value=True)

        rs_s = calc_rsi(h["Close"])
        fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.60, 0.20, 0.20])
        fig.add_trace(go.Candlestick(x=h.index, open=h["Open"], high=h["High"], low=h["Low"], close=h["Close"], name="Price", increasing_line_color="#22C55E", decreasing_line_color="#EF4444"), row=1, col=1)

        if show_vwap:
            tp = (h["High"] + h["Low"] + h["Close"]) / 3
            vwap = (tp * h["Volume"]).groupby(h.index.date).cumsum() / h["Volume"].groupby(h.index.date).cumsum() if not tf.startswith("1D") else (tp * h["Volume"]).rolling(20).sum() / h["Volume"].rolling(20).sum()
            fig.add_trace(go.Scatter(x=h.index, y=vwap, name="VWAP", line=dict(color="#38BDF8", width=2)), row=1, col=1)

        if show_bb:
            bb_mid, bb_std = h["Close"].rolling(20).mean(), h["Close"].rolling(20).std()
            fig.add_trace(go.Scatter(x=h.index, y=bb_mid + 2 * bb_std, name="BB Upper", line=dict(color="rgba(56,189,248,0.45)", width=1, dash="dot")), row=1, col=1)
            fig.add_trace(go.Scatter(x=h.index, y=bb_mid - 2 * bb_std, name="BB Lower", fill="tonexty", fillcolor="rgba(56,189,248,0.07)", line=dict(color="rgba(56,189,248,0.45)", width=1, dash="dot")), row=1, col=1)

        if show_sma:
            fig.add_trace(go.Scatter(x=h.index, y=h["Close"].rolling(20).mean(), name="SMA 20", line=dict(color="#F59E0B", width=1.4)), row=1, col=1)
            fig.add_trace(go.Scatter(x=h.index, y=h["Close"].rolling(50).mean(), name="SMA 50", line=dict(color="#10B981", width=1.4)), row=1, col=1)
            fig.add_trace(go.Scatter(x=h.index, y=h["Close"].rolling(200).mean(), name="SMA 200", line=dict(color="#A855F7", width=1.6)), row=1, col=1)

        if show_sr:
            recent = h.tail(30)
            res_lvl, sup_lvl = float(recent["High"].max()), float(recent["Low"].min())
            fig.add_hline(y=res_lvl, line_dash="dash", line_color="#EF4444", annotation_text=f"Resistance ${res_lvl:.2f}", annotation_position="top left", row=1, col=1)
            fig.add_hline(y=sup_lvl, line_dash="dash", line_color="#22C55E", annotation_text=f"Support ${sup_lvl:.2f}", annotation_position="bottom left", row=1, col=1)

        step = pd.Timedelta(minutes=15) if tf.startswith("15m") else (pd.Timedelta(hours=1) if tf.startswith("1H") else pd.Timedelta(days=1))
        for dt in rs_s[rs_s < 35].index:
            fig.add_vrect(x0=dt, x1=dt + step, fillcolor="#22C55E", opacity=0.14, line_width=0, row=1, col=1)
        for dt in rs_s[rs_s > 70].index:
            fig.add_vrect(x0=dt, x1=dt + step, fillcolor="#EF4444", opacity=0.14, line_width=0, row=1, col=1)

        vol_colors = ["#22C55E" if c >= o else "#EF4444" for c, o in zip(h["Close"], h["Open"])]
        fig.add_trace(go.Bar(x=h.index, y=h["Volume"], name="Volume", marker_color=vol_colors, opacity=0.75), row=2, col=1)
        fig.add_trace(go.Scatter(x=h.index, y=h["Volume"].rolling(20).mean(), name="Avg Vol (20D)", line=dict(color="#F59E0B", width=1.3)), row=2, col=1)

        macd_line = h["Close"].ewm(span=12, adjust=False).mean() - h["Close"].ewm(span=26, adjust=False).mean()
        sig_line = macd_line.ewm(span=9, adjust=False).mean()
        macd_hist = macd_line - sig_line
        hist_colors = ["#22C55E" if v >= 0 else "#EF4444" for v in macd_hist]
        fig.add_trace(go.Bar(x=h.index, y=macd_hist, name="MACD Hist", marker_color=hist_colors, opacity=0.7), row=3, col=1)
        fig.add_trace(go.Scatter(x=h.index, y=macd_line, name="MACD", line=dict(color="#38BDF8", width=1.4)), row=3, col=1)
        fig.add_trace(go.Scatter(x=h.index, y=sig_line, name="Signal", line=dict(color="#F59E0B", width=1.4)), row=3, col=1)

        fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
        fig.update_layout(height=680, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=20, b=0), legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0))
        fig.update_yaxes(title_text="Price ($)", row=1, col=1)
        fig.update_yaxes(title_text="Volume", row=2, col=1)
        fig.update_yaxes(title_text="MACD", row=3, col=1)
        st.plotly_chart(fig, use_container_width=True)

    st.subheader(f"🎯 Position Sizer & What-If Simulator: {picked}")
    p1, p2, p3, p4 = st.columns(4)
    acct_size = p1.number_input("Trading Account ($)", min_value=100, value=10000, step=500)
    risk_pct = p2.number_input("Max Risk per Trade (%)", min_value=0.25, max_value=10.0, value=1.0, step=0.25)
    risk_per_share = max(0.01, row["Price"] - stop_px)
    rec_shares = int((acct_size * (risk_pct / 100)) // risk_per_share)
    p3.metric("Recommended Position", f"{rec_shares:,} Shares", f"Cost: ${rec_shares * row['Price']:,.2f}")
    p4.metric("Max Loss at Stop", f"-${rec_shares * risk_per_share:,.2f}", f"Stop: ${stop_px:.2f}")

    w1, w2, w3 = st.columns(3)
    shares_held = w1.number_input("What-If Shares", min_value=0, value=max(1, rec_shares), step=10)
    what_if_pct = w2.slider("What-If Move (%) — e.g. +100% Catalyst or -40% Drop", -80, 300, 50, 5)
    sim_price = row["Price"] * (1 + what_if_pct / 100)
    w3.metric("Simulated Price", f"${sim_price:.2f} ({what_if_pct:+d}%)", f"P&L Impact: ${(sim_price - row['Price']) * shares_held:+,.2f}")

    st.divider()
    st.subheader("💼 Live Open Trades & Unrealized P&L Tracker")
    t_col1, t_col2, t_col3, t_col4, t_col5 = st.columns([1.2, 1, 1, 1, 1])
    t_sym = t_col1.selectbox("Ticker", st.session_state.syms, index=st.session_state.syms.index(picked) if picked in st.session_state.syms else 0)
    t_sh = t_col2.number_input("Shares", min_value=1, value=max(1, rec_shares), step=10, key="tr_sh")
    t_ent = t_col3.number_input("Entry ($)", min_value=0.01, value=float(price_map.get(t_sym, row["Price"])), step=0.05, format="%.2f", key="tr_ent")
    t_stp = t_col4.number_input("Stop ($)", min_value=0.01, value=float(max(0.01, price_map.get(t_sym, row["Price"]) * 0.92)), step=0.05, format="%.2f", key="tr_stp")
    if t_col5.button("Log Trade", use_container_width=True):
        st.session_state.trades.append({"Symbol": t_sym, "Shares": t_sh, "Entry": t_ent, "Stop": t_stp})
        st.rerun()

    if st.session_state.trades:
        t_rows = []
        tot_pnl = 0.0
        for tr_item in st.session_state.trades:
            s_name = tr_item["Symbol"]
            cur_p = price_map.get(s_name, tr_item["Entry"])
            pnl_d = (cur_p - tr_item["Entry"]) * tr_item["Shares"]
            pnl_p = ((cur_p / tr_item["Entry"]) - 1) * 100
            to_stop = ((cur_p / tr_item["Stop"]) - 1) * 100
            tot_pnl += pnl_d
            t_rows.append({"Symbol": s_name, "Shares": tr_item["Shares"], "Entry": tr_item["Entry"], "Live Price": cur_p, "Stop-Loss": tr_item["Stop"], "To Stop": to_stop, "P&L ($)": pnl_d, "P&L (%)": pnl_p})
        t_df = pd.DataFrame(t_rows)
        st.metric("Total Open Unrealized P&L", f"${tot_pnl:+,.2f}")
        st.dataframe(t_df.style.format({"Entry": "${:.2f}", "Live Price": "${:.2f}", "Stop-Loss": "${:.2f}", "To Stop": "{:+.1f}%", "P&L ($)": "${:+,.2f}", "P&L (%)": "{:+.2f}%"}), use_container_width=True, hide_index=True)
        if st.button("Clear All Logged Trades"):
            st.session_state.trades = []
            st.rerun()
    else:
        st.caption("No active trades logged yet. Use the inputs above to track live open P&L.")

    st.divider()
    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("🟢 Bullish Catalysts")
        for x in catalysts[:5]:
            st.markdown(x)
        if not catalysts:
            st.caption("No recent catalyst headlines.")
    with c2:
        st.subheader("🔴 Risks & Red Flags")
        for x in risks[:5]:
            st.markdown(x)
        if not risks:
            st.caption("No dilution/risk flags detected.")
    with c3:
        st.subheader("Insider Transactions")
        if not ins_df.empty:
            st.dataframe(ins_df, use_container_width=True, hide_index=True)
        else:
            st.caption("No recent insider filings.")

if live_refresh:
    time.sleep(300)
    st.rerun()
