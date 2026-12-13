import json
import urllib.request
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="Momentum & 0DTE Scalper", layout="wide")

st.sidebar.title("🚀 Scalper Controls")
prepost = st.sidebar.checkbox("Include Pre & After-Hours", value=True)
max_px = st.sidebar.slider("Max Penny Stock Price ($)", 1.0, 50.0, 15.0, 1.0)
min_px = st.sidebar.number_input("Min Stock Price ($)", 0.05, 5.0, 0.20, 0.05)
scalp_shares = st.sidebar.number_input("Scalp Share Size", min_value=10, value=100, step=50)
custom_scan = st.sidebar.text_input("Force-Check Tickers (comma separated)", placeholder="e.g. AUID, AMBR, SPWR, BURU").upper().strip()

def calc_rsi(series, period=14):
    d = series.diff()
    gain = d.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    return 100 - (100 / (1 + gain / loss))

@st.cache_data(ttl=120)
def fetch_market_movers(extra_syms=""):
    tickers = set()
    for scr in ["day_gainers", "most_actives", "small_cap_gainers"]:
        try:
                       url = "https://yahoo.com" + scr + "&count=40"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8"))
            quotes = data.get("finance", {}).get("result", [{}])[0].get("quotes", [])
            for q in quotes:
                sym = q.get("symbol", "")
                if sym and sym.isalpha() and len(sym) <= 5:
                    tickers.add(sym)
        except Exception:
            pass

    fallback = ["AUID", "AMBR", "SPWR", "BURU", "SLNH", "ONDS", "EOSE", "SOUN", "MULN", "FFIE", "PLUG", "FCEL", "LCID", "RIVN", "MARA", "RIOT", "BITF", "CLSK"]
    tickers.update(fallback)
    if extra_syms:
        for s in extra_syms.split(","):
            clean = s.strip()
            if clean:
                tickers.add(clean)
    return sorted(list(tickers))

@st.cache_data(ttl=90)
def scan_runners(syms, p_min, p_max, ext_hours=True):
    if not syms:
        return pd.DataFrame()
    raw = yf.download(syms, period="5d", interval="5m", prepost=ext_hours, group_by="ticker", auto_adjust=True, progress=False)
    daily = yf.download(syms, period="10d", interval="1d", group_by="ticker", auto_adjust=True, progress=False)
    rows = []
    for s in syms:
        try:
            sub = raw[s].dropna() if isinstance(raw.columns, pd.MultiIndex) else raw.dropna()
            d_sub = daily[s].dropna() if isinstance(daily.columns, pd.MultiIndex) else daily.dropna()
            if len(sub) < 20 or len(d_sub) < 2:
                continue
            live_px = float(sub["Close"].iloc[-1])
            if not (p_min <= live_px <= p_max):
                continue

            prev_close = float(d_sub["Close"].iloc[-2]) if sub.index[-1].date() == d_sub.index[-1].date() else float(d_sub["Close"].iloc[-1])
            chg_pct = ((live_px / prev_close) - 1) * 100

            today_bars = sub[sub.index.date == sub.index[-1].date()]
            if today_bars.empty:
                continue
            tp = (today_bars["High"] + today_bars["Low"] + today_bars["Close"]) / 3
            vwap = float((tp * today_bars["Volume"]).sum() / max(1, today_bars["Volume"].sum()))
            above_vwap = live_px >= vwap

            avg_vol = float(d_sub["Volume"].iloc[:-1].mean()) if len(d_sub) > 1 else float(d_sub["Volume"].mean())
            today_vol = float(today_bars["Volume"].sum())
            rel_vol = today_vol / max(1.0, avg_vol)

            rsi_5m = float(calc_rsi(sub["Close"]).iloc[-1])
            ema9 = float(sub["Close"].ewm(span=9, adjust=False).mean().iloc[-1])

            if chg_pct >= 12 and above_vwap and rel_vol >= 1.5 and rsi_5m < 72 and live_px >= ema9:
                action = "🚀 CATCH EARLY SQUEEZE"
            elif chg_pct >= 25 and (rsi_5m >= 74 or live_px < ema9):
                action = "💰 TAKE +20-50% PROFIT"
            elif above_vwap and rel_vol >= 2.0 and rsi_5m < 68:
                action = "👀 BUILDING MOMENTUM"
            elif not above_vwap:
                action = "🛑 BELOW VWAP (AVOID)"
            else:
                action = "⚪ WATCH"

            rows.append({
                "Symbol": s,
                "Live Price": live_px,
                "Move %": chg_pct,
                "Rel Vol": rel_vol,
                "5m RSI": rsi_5m,
                "VWAP": vwap,
                "Status": "Above VWAP" if above_vwap else "Below VWAP",
                "Scalp Signal": action
            })
        except Exception:
            continue

    df_out = pd.DataFrame(rows)
    if not df_out.empty:
        df_out = df_out.sort_values(by=["Move %", "Rel Vol"], ascending=False).reset_index(drop=True)
    return df_out

st.title("🚀 Live Momentum Squeeze & 0DTE Options Scalper")
st.caption("Scans Pre-Market, Regular Session, and After-Hours for fast +20% to +50% penny runners and QQQ/NVDA intraday reversals.")

tab_penny, tab_opt = st.tabs(["🔥 Cheap Stock Squeeze Scanner ($0.20–$15)", "⚡ QQQ & NVDA Intraday Options Reversal"])

with tab_penny:
    if st.button("🔄 Refresh Live Runners Now"):
        st.cache_data.clear()
        st.rerun()

    universe = fetch_market_movers(custom_scan)
    runners_df = scan_runners(universe, min_px, max_px, prepost)

    if runners_df.empty:
        st.warning("No stocks matched your price range right now. Try raising Max Penny Stock Price or typing tickers in the sidebar.")
    else:
        sig_pal = {
            "🚀 CATCH EARLY SQUEEZE": "background-color:#22C55E;color:white;font-weight:bold",
            "💰 TAKE +20-50% PROFIT": "background-color:#F59E0B;color:black;font-weight:bold",
            "👀 BUILDING MOMENTUM": "background-color:#3B82F6;color:white;font-weight:bold",
            "🛑 BELOW VWAP (AVOID)": "background-color:#EF4444;color:white",
            "⚪ WATCH": "background-color:#374151;color:white"
        }

        grid = st.dataframe(
            runners_df.style
            .map(lambda v: sig_pal.get(v, ""), subset=["Scalp Signal"])
            .format({"Live Price": "${:.4f}", "Move %": "{:+.2f}%", "Rel Vol": "{:.1f}x", "5m RSI": "{:.1f}", "VWAP": "${:.4f}"}),
            on_select="rerun",
            selection_mode="single-row",
            use_container_width=True,
            hide_index=True,
            height=400
        )

        idx = grid.selection.rows[0] if grid.selection.rows else 0
        sel = runners_df.iloc[idx]
        sym = sel["Symbol"]
        entry_px = sel["Live Price"]

        st.divider()
        st.subheader(f"⚡ Quick Scalp Profit Plan: {sym} ({scalp_shares} Shares @ ${entry_px:.4f})")
        s1, s2, s3, s4, s5 = st.columns(5)
        stop_px = min(sel["VWAP"] * 0.98, entry_px * 0.92)
        t20 = entry_px * 1.20
        t30 = entry_px * 1.30
        t50 = entry_px * 1.50
        s1.metric("Position Cost", f"${entry_px * scalp_shares:,.2f}", f"{scalp_shares} Shares")
        s2.metric("Hard Stop-Loss", f"${stop_px:.4f}", f"Max Loss: -${(entry_px - stop_px) * scalp_shares:,.2f}")
        s3.metric("Target +20% (Quick)", f"${t20:.4f}", f"Profit: +${(t20 - entry_px) * scalp_shares:,.2f}")
        s4.metric("Target +30% (Core)", f"${t30:.4f}", f"Profit: +${(t30 - entry_px) * scalp_shares:,.2f}")
        s5.metric("Target +50% (Runner)", f"${t50:.4f}", f"Profit: +${(t50 - entry_px) * scalp_shares:,.2f}")

        tf = st.radio("Scalp Chart Timeframe", ["1m", "2m", "5m", "15m", "30m", "1H", "2H"], index=2, horizontal=True)
        if tf == "1m":
            h = yf.Ticker(sym).history(period="2d", interval="1m", prepost=prepost)
        elif tf == "2m":
            h = yf.Ticker(sym).history(period="5d", interval="2m", prepost=prepost)
        elif tf == "5m":
            h = yf.Ticker(sym).history(period="5d", interval="5m", prepost=prepost)
        elif tf == "15m":
            h = yf.Ticker(sym).history(period="1mo", interval="15m", prepost=prepost)
        elif tf == "30m":
            h = yf.Ticker(sym).history(period="1mo", interval="30m", prepost=prepost)
        elif tf == "1H":
            h = yf.Ticker(sym).history(period="1mo", interval="1h", prepost=prepost)
        else:
            h_raw = yf.Ticker(sym).history(period="2mo", interval="1h", prepost=prepost)
            h = h_raw.resample("2h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna() if not h_raw.empty else h_raw

        if not h.empty:
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.75, 0.25])
            fig.add_trace(go.Candlestick(x=h.index, open=h["Open"], high=h["High"], low=h["Low"], close=h["Close"], name=sym, increasing_line_color="#22C55E", decreasing_line_color="#EF4444"), row=1, col=1)
            tp = (h["High"] + h["Low"] + h["Close"]) / 3
            vwap_line = (tp * h["Volume"]).groupby(h.index.date).cumsum() / h["Volume"].groupby(h.index.date).cumsum()
            fig.add_trace(go.Scatter(x=h.index, y=vwap_line, name="Intraday VWAP", line=dict(color="#38BDF8", width=2)), row=1, col=1)
            fig.add_trace(go.Scatter(x=h.index, y=h["Close"].ewm(span=9, adjust=False).mean(), name="9 EMA (Fast)", line=dict(color="#F59E0B", width=1.5)), row=1, col=1)
            fig.add_trace(go.Scatter(x=h.index, y=h["Close"].ewm(span=20, adjust=False).mean(), name="20 EMA (Trend)", line=dict(color="#A855F7", width=1.5)), row=1, col=1)
            fig.add_hline(y=t20, line_dash="dot", line_color="#22C55E", annotation_text=f"+20% Target ${t20:.3f}", row=1, col=1)
            fig.add_hline(y=stop_px, line_dash="dash", line_color="#EF4444", annotation_text=f"Stop ${stop_px:.3f}", row=1, col=1)

            v_cols = ["#22C55E" if c >= o else "#EF4444" for c, o in zip(h["Close"], h["Open"])]
            fig.add_trace(go.Bar(x=h.index, y=h["Volume"], name="Volume", marker_color=v_cols, opacity=0.8), row=2, col=1)
            fig.update_layout(height=540, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=20, b=0))
            st.plotly_chart(fig, use_container_width=True)

with tab_opt:
    st.subheader("⚡ QQQ & NVDA Intraday Reversal & Cheap Options Finder")
    o_col1, o_col2, o_col3 = st.columns(3)
    opt_sym = o_col1.selectbox("Select Ticker", ["QQQ", "NVDA", "SPY", "TSLA"])
    opt_tf = o_col2.selectbox("Reversal Timeframe", ["1m", "2m", "5m", "15m", "30m", "1H"], index=2)
    max_opt_px = o_col3.number_input("Max Option Price ($)", min_value=0.10, max_value=10.0, value=2.50, step=0.25)

    oh = yf.Ticker(opt_sym).history(period="5d", interval=opt_tf, prepost=prepost)
    if not oh.empty:
        cur_u = float(oh["Close"].iloc[-1])
        otp = (oh["High"] + oh["Low"] + oh["Close"]) / 3
        ovwap = float(((otp * oh["Volume"]).groupby(oh.index.date).cumsum() / oh["Volume"].groupby(oh.index.date).cumsum()).iloc[-1])
        orsi = float(calc_rsi(oh["Close"]).iloc[-1])
        dist_vwap = ((cur_u / ovwap) - 1) * 100

        m1, m2, m3 = st.columns(3)
        m1.metric(f"{opt_sym} Live Price", f"${cur_u:.2f}", f"{dist_vwap:+.2f}% vs VWAP")
        m2.metric("Intraday VWAP", f"${ovwap:.2f}")
        m3.metric(f"{opt_tf} RSI", f"{orsi:.1f}")

        if orsi <= 32 and cur_u < ovwap:
            st.success(f"🟢 **CALL REVERSAL SETUP:** {opt_sym} is oversold ({opt_tf} RSI {orsi:.1f}) and stretched {dist_vwap:.2f}% below VWAP — watch for a bounce back toward ${ovwap:.2f} VWAP!")
            rec_side = "calls"
        elif orsi >= 68 and cur_u > ovwap:
            st.error(f"🔴 **PUT REVERSAL SETUP:** {opt_sym} is overbought ({opt_tf} RSI {orsi:.1f}) and stretched {dist_vwap:+.2f}% above VWAP — watch for a pullback toward ${ovwap:.2f} VWAP!")
            rec_side = "puts"
        else:
            st.info(f"⚪ **NO EXTREME REVERSAL YET:** {opt_sym} RSI is {orsi:.1f} ({dist_vwap:+.2f}% vs VWAP). Wait for RSI < 32 (Calls) or > 68 (Puts).")
            rec_side = "calls" if cur_u <= ovwap else "puts"

        try:
            tk_o = yf.Ticker(opt_sym)
            exps = tk_o.options or []
            if exps:
                near_exp = exps[0]
                chain = tk_o.option_chain(near_exp)
                cdf = chain.calls if rec_side == "calls" else chain.puts
                cheap = cdf[(cdf["lastPrice"] > 0.05) & (cdf["lastPrice"] <= max_opt_px)].copy()
                if rec_side == "calls":
                    cheap = cheap[cheap["strike"] >= cur_u * 0.99].head(6)
                else:
                    cheap = cheap[cheap["strike"] <= cur_u * 1.01].tail(6)
                if not cheap.empty:
                    show_cols = [c for c in ["contractSymbol", "strike", "bid", "ask", "lastPrice", "volume", "impliedVolatility"] if c in cheap.columns]
                    st.write(f"**Nearest Cheap {rec_side.upper()} (Expiry: {near_exp}):**")
                    st.dataframe(cheap[show_cols], use_container_width=True, hide_index=True)
        except Exception:
            st.caption("Live option chain unavailable right now (market closed or weekend).")

