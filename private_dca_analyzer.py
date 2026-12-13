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
nav_page = st.sidebar.radio("Navigation", ["📈 Daily Trading Terminal", "💼 My Real Portfolio (IBKR)"])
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
        pass
    return quotes

@st.cache_data(ttl=600)
def fetch_intel(sym):
    tk = yf.Ticker(sym)
    ins_clean = pd.DataFrame()
    try:
        raw_ins = tk.insider_transactions
        if raw_ins is not None and not raw_ins.empty:
            cols = [c for c in ["Start Date", "Insider", "Text", "Shares", "Value"] if c in raw_ins.columns]
            ins_clean = raw_ins[cols].copy()
            if "Value" in ins_clean.columns:
                ins_clean = ins_clean[ins_clean["Value"].fillna(0) > 0]
            ins_clean = ins_clean.head(8)
    except Exception:
        pass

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
        q = urllib.parse.quote(f"{sym} stock")
        rss_url = "https://" + "https://google.com" + q + "&hl=en-US&gl=US&ceid=US:en"
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
        xml_data = urllib.request.urlopen(req, timeout=5).read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:8]:
            t_txt = item.findtext("title") or ""
            l_txt = item.findtext("link") or ""
            if t_txt:
                raw_items.append((t_txt, l_txt))
    except Exception:
        pass

    seen, catalysts, risks = set(), [], []
    bull_words = ["guidance", "contract", "order", "acquisition", "beat", "surge", "launch", "partnership", "upgrade", "growth", "100m", "million", "approval", "profit"]
    bear_words = ["offering", "dilution", "reverse split", "delisting", "miss", "drop", "lawsuit", "debt", "downgrade", "warning", "loss", "fraud", "sec probe"]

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

    return ins_clean, catalysts, risks, upside, tgt, short_str, earn_dt

if nav_page == "💼 My Real Portfolio (IBKR)":
    st.title("💼 My Real IBKR Portfolio & Live P&L")
    st.caption("Stocks update automatically with live market prices. Edit any cell below (Qty, Avg Price, or Option Mark Price) or add/remove rows anytime.")

    b1, b2, b3 = st.columns(3)
    if b1.button("🔄 Sync My Holdings to Watchlist Scanner", use_container_width=True):
        owned = sorted(list(set(st.session_state.ibkr_df["Ticker"].dropna().astype(str).str.upper().tolist())))
        merged = list(dict.fromkeys(owned + st.session_state.syms))
        st.session_state.syms = merged
        st.query_params["syms"] = ",".join(merged)
        st.success(f"Synced {len(owned)} tickers to your Daily Trading Terminal! Switch pages in the sidebar to view BUY/SELL signals.")

    if b2.button("♻️ Reset to Original IBKR Screenshot", use_container_width=True):
        st.session_state.ibkr_df = pd.DataFrame(IBKR_DEFAULT)
        st.rerun()

    uploaded_csv = b3.file_uploader("Upload IBKR Positions CSV (Optional)", type=["csv"], label_visibility="collapsed")
    if uploaded_csv is not None:
        try:
            csv_df = pd.read_csv(uploaded_csv)
            st.info(f"Loaded {len(csv_df)} rows from {uploaded_csv.name}.")
        except Exception as e:
            st.error(f"Could not read CSV: {e}")

    edited_df = st.data_editor(
        st.session_state.ibkr_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Instrument": st.column_config.TextColumn("Instrument", width="medium"),
            "Ticker": st.column_config.TextColumn("Underlying", width="small"),
            "Type": st.column_config.SelectboxColumn("Type", options=["Stock", "Option"], width="small"),
            "Qty": st.column_config.NumberColumn("Position", format="%.4g"),
            "Avg_Price": st.column_config.NumberColumn("Avg Price ($)", format="$%.4f"),
            "Manual_Last": st.column_config.NumberColumn("Option Mark / Fallback ($)", format="$%.4f")
        }
    )
    st.session_state.ibkr_df = edited_df

    stock_tickers = tuple(sorted(list(set(edited_df[edited_df["Type"] == "Stock"]["Ticker"].dropna().astype(str).str.upper().tolist()))))
    live_q = fetch_live_quotes(stock_tickers)

    calc_rows = []
    tot_cost, tot_val, tot_daily = 0.0, 0.0, 0.0
    for _, r in edited_df.iterrows():
        inst = str(r.get("Instrument", ""))
        tkr = str(r.get("Ticker", "")).upper().strip()
        ptype = str(r.get("Type", "Stock"))
        qty = float(r.get("Qty") or 0)
        avg_p = float(r.get("Avg_Price") or 0)
        man_p = float(r.get("Manual_Last") or 0)
        mult = 100.0 if ptype == "Option" else 1.0

        if ptype == "Stock" and tkr in live_q:
            last_p, chg_p = live_q[tkr]
        else:
            last_p, chg_p = man_p, 0.0

        cost_basis = qty * avg_p * mult
        mkt_val = qty * last_p * mult
        unrl_pnl = mkt_val - cost_basis
        unrl_pct = ((last_p / avg_p) - 1) * 100 if avg_p > 0 else 0.0
        daily_pnl = mkt_val * (chg_p / 100.0) if chg_p != 0 else 0.0

        tot_cost += cost_basis
        tot_val += mkt_val
        tot_daily += daily_pnl

        calc_rows.append({
            "Instrument": inst,
            "Type": ptype,
            "Position": qty,
            "Last": last_p,
            "Change %": chg_p,
            "Cost Basis": cost_basis,
            "Market Value": mkt_val,
            "Avg Price": avg_p,
            "Daily P&L": daily_pnl,
            "Unrealized P&L": unrl_pnl,
            "Return %": unrl_pct
        })

    res_df = pd.DataFrame(calc_rows)
    tot_unrl = tot_val - tot_cost
    tot_ret = ((tot_val / tot_cost) - 1) * 100 if tot_cost > 0 else 0.0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Cost Basis", f"${tot_cost:,.2f}")
    k2.metric("Live Market Value", f"${tot_val:,.2f}", f"Daily: ${tot_daily:+,.2f}")
    k3.metric("Total Unrealized P&L", f"${tot_unrl:+,.2f}", f"{tot_ret:+.2f}%")
    k4.metric("Open Positions", f"{len(res_df)}", f"{len(res_df[res_df['Type']=='Stock'])} Stocks / {len(res_df[res_df['Type']=='Option'])} Options")

    st.subheader("📊 Live Portfolio Breakdown")
    st.dataframe(
        res_df.style.format({
            "Position": "{:,.4g}",
            "Last": "${:.4f}",
            "Change %": "{:+.2f}%",
            "Cost Basis": "${:,.2f}",
            "Market Value": "${:,.2f}",
            "Avg Price": "${:.4f}",
            "Daily P&L": "${:+,.2f}",
            "Unrealized P&L": "${:+,.2f}",
            "Return %": "{:+.2f}%"
        }),
        use_container_width=True,
        hide_index=True,
        height=650
    )

else:
    add_s = st.sidebar.text_input("Add Ticker", placeholder="e.g. BURU").upper().strip()
    if st.sidebar.button("Add", use_container_width=True) and add_s:
        if add_s not in st.session_state.syms:
            st.session_state.syms.append(add_s)
            st.query_params["syms"] = ",".join(st.session_state.syms)
            st.rerun()

    if st.session_state.syms:
        rem_s = st.sidebar.selectbox("Remove Ticker", st.session_state.syms)
        if st.sidebar.button("Remove", use_container_width=True) and rem_s in st.session_state.syms:
            st.session_state.syms.remove(rem_s)
            st.query_params["syms"] = ",".join(st.session_state.syms)
            st.rerun()

    if st.sidebar.button("Reset Watchlist", use_container_width=True):
        st.session_state.syms = TICKERS.copy()
        st.query_params["syms"] = ",".join(TICKERS)
        st.rerun()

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
    mp4.metric("Market Mood", regime, f"SPY: {spy_chg:+.2f}%")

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
            vwap_tag = "—"

            try:
                df_h = raw_1h[sym].dropna() if isinstance(raw_1h.columns, pd.MultiIndex) else raw_1h.dropna()
                if len(df_h) > 15:
                    rsi_1h = float(calc_rsi(df_h["Close"]).iloc[-1])
                    if include_prepost:
                        live_px = float(df_h["Close"].iloc[-1])
                        if df_h.index[-1].date() > df_s.index[-1].date():
                            prev_px = float(c.iloc[-1])
                    last_day = df_h[df_h.index.date == df_h.index[-1].date()]
                    if not last_day.empty and last_day["Volume"].sum() > 0:
                        tp_h = (last_day["High"] + last_day["Low"] + last_day["Close"]) / 3
                        day_vwap = float((tp_h * last_day["Volume"]).sum() / last_day["Volume"].sum())
                        vwap_tag = "Above" if live_px >= day_vwap else "Below"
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
            if score >= 4:
                signal = "STRONG BUY"
            elif score == 3:
                signal = "BUY"
            elif rsi_1d > 75:
                signal = "SELL"
            elif rsi_1d > 65:
                signal = "TRIM"
            else:
                signal = "HOLD"

            rows.append({
                "Symbol": sym,
                "Price": live_px,
                "Chg%": chg_pct,
                "vs SPY": vs_spy,
                "1D RSI": rsi_1d,
                "1H RSI": rsi_1h,
                "VWAP": vwap_tag,
                "Vol": vol,
                "Score": score,
                "Setup": f"{score}/5 ★",
                "Signal": signal
            })
        except Exception:
            continue

    if not rows:
        st.warning("No stock data loaded. Click Reset Watchlist in the sidebar.")
    else:
        full_board = pd.DataFrame(rows)
        flt = st.radio(
            "Filter Stocks",
