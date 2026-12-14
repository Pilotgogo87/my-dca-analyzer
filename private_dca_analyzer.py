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
nav_page = st.sidebar.radio("Navigation", ["📈 Daily Trading Terminal", "💼 My Real Portfolio (IBKR)", "🚀 Momentum & 0DTE Scalper"])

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
FH_KEY = st.secrets.get("FINNHUB_KEY", "")
TG_TOKEN = st.secrets.get("TG_TOKEN", "")
TG_CHAT_ID = st.secrets.get("TG_CHAT_ID", "")

def send_tg_alert(alert_key, msg):
    if not TG_TOKEN or not TG_CHAT_ID:
        return False
    if "sent_alerts" not in st.session_state:
        st.session_state.sent_alerts = set()
    if alert_key in st.session_state.sent_alerts:
        return True
    try:
        u = "https://" + "api.telegram.org/bot" + TG_TOKEN + "/sendMessage?chat_id=" + str(TG_CHAT_ID) + "&text=" + urllib.parse.quote(msg)
        urllib.request.urlopen(u, timeout=4)
        st.session_state.sent_alerts.add(alert_key)
        return True
    except Exception:
        return False

if TG_TOKEN and TG_CHAT_ID:
    if st.sidebar.button("🔔 Test Telegram Alert", use_container_width=True):
        ok = send_tg_alert(f"test_{int(time.time())}", "🚀 Daily Trading Terminal connected! Live squeeze & buy alerts are active.")
        st.sidebar.success("Sent! Check Telegram.") if ok else st.sidebar.error("Failed — check TG_TOKEN in Secrets.")

@st.cache_data(ttl=20)
def fh_quote(sym):
    if not FH_KEY or not sym or sym.startswith("^"):
        return None
    try:
        base = "https://" + "finnhub.io/api/v1/quote?symbol="
        data = pd.io.json.loads(urllib.request.urlopen(base + sym + "&token=" + FH_KEY, timeout=3).read().decode("utf-8"))
        c = float(data.get("c") or 0)
        dp = float(data.get("dp") or 0)
        return (c, dp) if c > 0 else None
    except Exception:
        return None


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
@st.cache_data(ttl=3600)
def fetch_short_floats(syms_tuple):
    shorts = {}
    for s in syms_tuple:
        try:
            sf = (yf.Ticker(s).info or {}).get("shortPercentOfFloat")
            shorts[s] = round(float(sf) * 100, 1) if sf else 0.0
        except Exception:
            shorts[s] = 0.0
    return shorts

@st.cache_data(ttl=300)
def fetch_live_quotes(tickers_tuple):
    quotes = {}
    t_list = [t for t in tickers_tuple if t]
    if not t_list:
        return quotes
    if FH_KEY:
        for t in t_list[:25]:
            q = fh_quote(t)
            if q:
                quotes[t] = q
        if len(quotes) == len(t_list):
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
def fetch_option_quote(ticker, exp_str, strike, opt_type="call"):
    try:
        tk = yf.Ticker(ticker)
        exps = tk.options or []
        if not exps:
            return None
        target_dt = pd.to_datetime(exp_str)
        best_exp = min(exps, key=lambda d: abs((pd.to_datetime(d) - target_dt).days))
        if abs((pd.to_datetime(best_exp) - target_dt).days) > 10:
            return None
        chain = tk.option_chain(best_exp)
        df_opt = chain.calls if opt_type.lower() == "call" else chain.puts
        row_o = df_opt[abs(df_opt["strike"] - float(strike)) < 0.05]
        if row_o.empty:
            return None
        r = row_o.iloc[0]
        bid, ask, last = float(r.get("bid") or 0), float(r.get("ask") or 0), float(r.get("lastPrice") or 0)
        mark = (bid + ask) / 2 if (bid > 0 and ask > 0) else last
        return mark if mark > 0 else None
    except Exception:
        return None

def parse_ibkr_option(inst_name):
    parts = inst_name.split()
    if len(parts) >= 4:
        raw_tkr = "".join([ch for ch in parts[0] if ch.isalpha()])
        exp_txt = parts[1].replace("'", " 20")
        try:
            strike_val = float(parts[2])
            cp = parts[3].lower()
            return raw_tkr, exp_txt, strike_val, cp
        except Exception:
            pass
    return None, None, None, None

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
    if FH_KEY:
        try:
            d_to = pd.Timestamp.now().strftime("%Y-%m-%d")
            d_fr = (pd.Timestamp.now() - pd.Timedelta(days=5)).strftime("%Y-%m-%d")
            n_base = "https://" + "finnhub.io/api/v1/company-news?symbol="
            f_url = n_base + sym + "&from=" + d_fr + "&to=" + d_to + "&token=" + FH_KEY
            for item in pd.io.json.loads(urllib.request.urlopen(f_url, timeout=4).read().decode("utf-8"))[:8]:
                if item.get("headline"):
                    raw_items.append((item["headline"], item.get("url", "")))
        except Exception:
            pass

    try:
        q = urllib.parse.quote(f"{sym} stock")
        rss_url = "https://google.com" + q + "&hl=en-US&gl=US&ceid=US:en"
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
        elif ptype == "Option":
            u_tkr, exp_s, strk, cp = parse_ibkr_option(inst)
            live_opt = fetch_option_quote(u_tkr, exp_s, strk, cp) if u_tkr else None
            last_p = live_opt if live_opt is not None else man_p
            chg_p = 0.0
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
elif "Momentum" in nav_page:
    st.title("🚀 Live Momentum Squeeze & 0DTE Options Scalper")

    now_et = pd.Timestamp.now(tz="America/New_York")
    hr_min = now_et.hour * 60 + now_et.minute
    if now_et.weekday() >= 5 or hr_min < 240 or hr_min >= 1200:
        sess_tag = "⚪ US MARKET CLOSED (Pre-Market opens 10:00 CET / 04:00 ET)"
    elif 240 <= hr_min < 570:
        sess_tag = "🟡 PRE-MARKET ACTIVE (10:00–15:30 CET — Watch Thin Spreads)"
    elif 570 <= hr_min < 960:
        sess_tag = "🟢 REGULAR SESSION LIVE (15:30–22:00 CET — Peak Liquidity)"
    else:
        sess_tag = "🟠 AFTER-HOURS ACTIVE (22:00–02:00 CET)"
    st.caption(f"{sess_tag} | Scans for +20% to +50% penny runners and 0DTE reversals.")

    sc1, sc2, sc3, sc4 = st.columns(4)
    min_px = sc1.number_input("Min Stock Price ($)", 0.01, 100.0, 0.20, 0.05)
    max_px = sc2.number_input("Max Stock Price ($)", 0.10, 5000.0, 1600.0, 1.0)

    scalp_shares = sc3.number_input("Scalp Share Size", min_value=10, value=100, step=50)
    custom_scan = sc4.text_input("Extra Tickers", placeholder="e.g. AUID, AMBR, SPWR").upper().strip()

    tab_penny, tab_opt = st.tabs(["🔥 Cheap Stock Squeeze Scanner ($0.20–$15)", "⚡ QQQ & NVDA Intraday Options Reversal"])

    with tab_penny:
        if st.button("🔄 Refresh Live Runners Now"):
            st.cache_data.clear()
            st.rerun()

        movers = {"AUID", "AMBR", "SPWR", "BURU", "SLNH", "ONDS", "EOSE", "SOUN", "MULN", "FFIE", "PLUG", "FCEL", "LCID", "RIVN", "MARA", "RIOT", "BITF", "CLSK"}
        movers.update(st.session_state.syms)

        if FH_KEY:
            for cat in ["general", "merger"]:
                try:
                    fh_u = "https://" + "finnhub.io/api/v1/news?category=" + cat + "&token=" + FH_KEY
                    for art in pd.io.json.loads(urllib.request.urlopen(fh_u, timeout=4).read().decode("utf-8"))[:30]:
                        rel = str(art.get("related", ""))
                        for tk_rel in rel.split(","):
                            c_tk = tk_rel.strip().upper()
                            if c_tk and c_tk.isalpha() and len(c_tk) <= 5:
                                movers.add(c_tk)
                except Exception:
                    pass
        for scr in ["day_gainers", "small_cap_gainers", "most_actives", "aggressive_small_caps", "undervalued_growth_stocks"]:
            try:
                host = "query1.finance." + "yahoo.com"
                path = "/v1/finance/screener/predefined/saved?formatted=false&scrIds=" + scr + "&count=50"
                req = urllib.request.Request("https://" + host + path, headers={"User-Agent": "Mozilla/5.0"})
                js = pd.io.json.loads(urllib.request.urlopen(req, timeout=5).read().decode("utf-8"))
                for q in js.get("finance", {}).get("result", [{}])[0].get("quotes", []):
                    s_code = q.get("symbol", "")
                    if s_code and s_code.isalpha() and len(s_code) <= 5:
                        movers.add(s_code)
            except Exception:
                pass
        if custom_scan:
            movers.update([x.strip() for x in custom_scan.split(",") if x.strip()])


        if custom_scan:
            movers.update([x.strip() for x in custom_scan.split(",") if x.strip()])

        m_list = sorted(list(movers))
        raw_m = yf.download(m_list, period="5d", interval="5m", prepost=include_prepost, group_by="ticker", auto_adjust=True, progress=False)
        day_m = yf.download(m_list, period="10d", interval="1d", group_by="ticker", auto_adjust=True, progress=False)

        m_rows = []
        for s in m_list:
            try:
                sub = raw_m[s].dropna() if isinstance(raw_m.columns, pd.MultiIndex) else raw_m.dropna()
                d_sub = day_m[s].dropna() if isinstance(day_m.columns, pd.MultiIndex) else day_m.dropna()
                if len(sub) < 20 or len(d_sub) < 2:
                    continue
                live_px = float(sub["Close"].iloc[-1])
                if not (min_px <= live_px <= max_px):
                    continue
                prev_c = float(d_sub["Close"].iloc[-2]) if sub.index[-1].date() == d_sub.index[-1].date() else float(d_sub["Close"].iloc[-1])
                chg_p = ((live_px / prev_c) - 1) * 100
                t_bars = sub[sub.index.date == sub.index[-1].date()]
                if t_bars.empty:
                    continue
                tp = (t_bars["High"] + t_bars["Low"] + t_bars["Close"]) / 3
                vwap = float((tp * t_bars["Volume"]).sum() / max(1, t_bars["Volume"].sum()))
                abv = live_px >= vwap
                avg_v = float(d_sub["Volume"].iloc[:-1].mean()) if len(d_sub) > 1 else float(d_sub["Volume"].mean())
                r_vol = float(t_bars["Volume"].sum()) / max(1.0, avg_v)
                rsi_5 = float(calc_rsi(sub["Close"]).iloc[-1])
                ema9 = float(sub["Close"].ewm(span=9, adjust=False).mean().iloc[-1])
                bar_vol_avg = float(sub["Volume"].iloc[-21:-1].mean()) if len(sub) > 21 else float(sub["Volume"].mean())
                bar_spike = float(sub["Volume"].iloc[-1]) / max(1.0, bar_vol_avg)
                bar_chg = ((live_px / float(sub["Close"].iloc[-2])) - 1) * 100

                if bar_spike >= 4.0 and bar_chg >= 2.0 and abv and live_px >= ema9 and chg_p < 25 and rsi_5 < 75:
                    act = "⚡ EARLY IGNITION"
                    prio = 1
                elif chg_p >= 10 and abv and (r_vol >= 1.5 or chg_p >= 12) and rsi_5 < 72 and live_px >= ema9:

                    act = "🚀 CATCH SQUEEZE"
                    prio = 2
                elif chg_p >= 25 and (rsi_5 >= 74 or live_px < ema9):
                    act = "💰 TAKE +20-50% PROFIT"
                    prio = 3
                elif abv and (r_vol >= 2.0 or bar_spike >= 2.5) and rsi_5 < 68:
                    act = "👀 VOLUME BUILDING"
                    prio = 4
                elif not abv:
                    act = "🛑 BELOW VWAP (AVOID)"
                    prio = 6
                else:
                    act = "⚪ WATCH"
                    prio = 5

                m_rows.append({"Prio": prio, "Symbol": s, "Live Price": live_px, "Move %": chg_p, "5m Spike": bar_spike, "Rel Vol": r_vol, "5m RSI": rsi_5, "VWAP": vwap, "Scalp Signal": act})
                if prio in (1, 2):
                    send_tg_alert(f"scalp_{s}_{act}", f"{act}: {s} @ ${live_px:.4f} ({chg_p:+.1f}% | 5m Spike {bar_spike:.1f}x | RSI {rsi_5:.0f})")

            except Exception:
                continue

        if not m_rows:
            st.warning("No stocks matched your price range right now. Try adjusting Min/Max price above.")
        else:
            run_df = pd.DataFrame(m_rows).sort_values(by=["Prio", "5m Spike", "Move %"], ascending=[True, False, False]).drop(columns=["Prio"]).reset_index(drop=True)
            s_pal = {"⚡ EARLY IGNITION": "background-color:#8B5CF6;color:white;font-weight:bold", "🚀 CATCH SQUEEZE": "background-color:#22C55E;color:white;font-weight:bold", "💰 TAKE +20-50% PROFIT": "background-color:#F59E0B;color:black;font-weight:bold", "👀 VOLUME BUILDING": "background-color:#3B82F6;color:white;font-weight:bold", "🛑 BELOW VWAP (AVOID)": "background-color:#EF4444;color:white", "⚪ WATCH": "background-color:#374151;color:white"}
            s_grid = st.dataframe(run_df.style.map(lambda v: s_pal.get(v, ""), subset=["Scalp Signal"]).format({"Live Price": "${:.4f}", "Move %": "{:+.2f}%", "5m Spike": "{:.1f}x", "Rel Vol": "{:.1f}x", "5m RSI": "{:.1f}", "VWAP": "${:.4f}"}), on_select="rerun", selection_mode="single-row", use_container_width=True, hide_index=True, height=380)

            s_idx = s_grid.selection.rows[0] if s_grid.selection.rows else 0
            sel_r = run_df.iloc[s_idx]
            s_sym, e_px = sel_r["Symbol"], sel_r["Live Price"]

            st.divider()
            st.subheader(f"⚡ Quick Scalp Profit Plan: {s_sym} ({scalp_shares} Shares @ ${e_px:.4f})")
            c1, c2, c3, c4, c5 = st.columns(5)
            stp_p = min(sel_r["VWAP"] * 0.98, e_px * 0.92)
            c1.metric("Position Cost", f"${e_px * scalp_shares:,.2f}", f"{scalp_shares} Shares")
            c2.metric("Hard Stop-Loss", f"${stp_p:.4f}", f"Max Loss: -${(e_px - stp_p) * scalp_shares:,.2f}")
            c3.metric("Target +20% (Quick)", f"${e_px * 1.20:.4f}", f"Profit: +${e_px * 0.20 * scalp_shares:,.2f}")
            c4.metric("Target +30% (Core)", f"${e_px * 1.30:.4f}", f"Profit: +${e_px * 0.30 * scalp_shares:,.2f}")
            c5.metric("Target +50% (Runner)", f"${e_px * 1.50:.4f}", f"Profit: +${e_px * 0.50 * scalp_shares:,.2f}")

            stf = st.radio("Scalp Chart Timeframe", ["1m", "2m", "5m", "15m", "30m", "1H", "2H"], index=2, horizontal=True)
            if stf == "1m":
                sh = yf.Ticker(s_sym).history(period="2d", interval="1m", prepost=include_prepost)
            elif stf == "2m":
                sh = yf.Ticker(s_sym).history(period="5d", interval="2m", prepost=include_prepost)
            elif stf == "5m":
                sh = yf.Ticker(s_sym).history(period="5d", interval="5m", prepost=include_prepost)
            elif stf == "15m":
                sh = yf.Ticker(s_sym).history(period="1mo", interval="15m", prepost=include_prepost)
            elif stf == "30m":
                sh = yf.Ticker(s_sym).history(period="1mo", interval="30m", prepost=include_prepost)
            elif stf == "1H":
                sh = yf.Ticker(s_sym).history(period="1mo", interval="1h", prepost=include_prepost)
            else:
                sh_r = yf.Ticker(s_sym).history(period="2mo", interval="1h", prepost=include_prepost)
                sh = sh_r.resample("2h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna() if not sh_r.empty else sh_r

            if not sh.empty:
                sfig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.75, 0.25])
                sfig.add_trace(go.Candlestick(x=sh.index, open=sh["Open"], high=sh["High"], low=sh["Low"], close=sh["Close"], name=s_sym, increasing_line_color="#22C55E", decreasing_line_color="#EF4444"), row=1, col=1)
                tp_s = (sh["High"] + sh["Low"] + sh["Close"]) / 3
                vw_s = (tp_s * sh["Volume"]).groupby(sh.index.date).cumsum() / sh["Volume"].groupby(sh.index.date).cumsum()
                sfig.add_trace(go.Scatter(x=sh.index, y=vw_s, name="Intraday VWAP", line=dict(color="#38BDF8", width=2)), row=1, col=1)
                sfig.add_trace(go.Scatter(x=sh.index, y=sh["Close"].ewm(span=9, adjust=False).mean(), name="9 EMA", line=dict(color="#F59E0B", width=1.5)), row=1, col=1)
                sfig.add_trace(go.Scatter(x=sh.index, y=sh["Close"].ewm(span=20, adjust=False).mean(), name="20 EMA", line=dict(color="#A855F7", width=1.5)), row=1, col=1)
                sfig.add_hline(y=e_px * 1.20, line_dash="dot", line_color="#22C55E", annotation_text=f"+20% ${e_px*1.20:.3f}", row=1, col=1)
                sfig.add_hline(y=stp_p, line_dash="dash", line_color="#EF4444", annotation_text=f"Stop ${stp_p:.3f}", row=1, col=1)
                vc = ["#22C55E" if c >= o else "#EF4444" for c, o in zip(sh["Close"], sh["Open"])]
                sfig.add_trace(go.Bar(x=sh.index, y=sh["Volume"], name="Volume", marker_color=vc, opacity=0.8), row=2, col=1)
                sfig.update_layout(height=540, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=20, b=0))
                st.plotly_chart(sfig, use_container_width=True)

    with tab_opt:
        st.subheader("⚡ High-Momentum 0DTE & Weekly Options Reversal Finder")
        oc1, oc2, oc3 = st.columns(3)
        hot_opts = ["QQQ", "NVDA", "SPY", "TSLA", "AMD", "MSTR", "COIN", "PLTR", "META", "AMZN", "AAPL", "IWM", "SMCI", "NFLX"]
        o_sym = oc1.selectbox("Select High-Volume Ticker", hot_opts)
        o_tf = oc2.selectbox("Reversal Timeframe", ["1m", "2m", "5m", "15m", "30m", "1H"], index=2)
        max_op = oc3.number_input("Max Option Price ($)", min_value=0.10, max_value=15.0, value=2.50, step=0.25)

        oh = yf.Ticker(o_sym).history(period="5d", interval=o_tf, prepost=include_prepost)
        if not oh.empty:
            cur_u = float(oh["Close"].iloc[-1])
            otp = (oh["High"] + oh["Low"] + oh["Close"]) / 3
            ovwap = float(((otp * oh["Volume"]).groupby(oh.index.date).cumsum() / oh["Volume"].groupby(oh.index.date).cumsum()).iloc[-1])
            orsi = float(calc_rsi(oh["Close"]).iloc[-1])
            d_vw = ((cur_u / ovwap) - 1) * 100

            om1, om2, om3 = st.columns(3)
            om1.metric(f"{o_sym} Live Price", f"${cur_u:.2f}", f"{d_vw:+.2f}% vs VWAP")
            om2.metric("Intraday VWAP", f"${ovwap:.2f}")
            om3.metric(f"{o_tf} RSI", f"{orsi:.1f}")

            if orsi <= 32 and cur_u < ovwap:
                st.success(f"🟢 **CALL REVERSAL SETUP:** {o_sym} is oversold ({o_tf} RSI {orsi:.1f}) and {d_vw:.2f}% below VWAP — watch for a bounce toward ${ovwap:.2f}!")
                r_side = "calls"
            elif orsi >= 68 and cur_u > ovwap:
                st.error(f"🔴 **PUT REVERSAL SETUP:** {o_sym} is overbought ({o_tf} RSI {orsi:.1f}) and {d_vw:+.2f}% above VWAP — watch for a pullback toward ${ovwap:.2f}!")
                r_side = "puts"
            else:
                st.info(f"⚪ **NO EXTREME REVERSAL YET:** {o_sym} RSI is {orsi:.1f} ({d_vw:+.2f}% vs VWAP). Wait for RSI < 32 (Calls) or > 68 (Puts).")
                r_side = "calls" if cur_u <= ovwap else "puts"

            try:
                tko = yf.Ticker(o_sym)
                exps = tko.options or []
                if exps:
                    n_exp = st.selectbox("Option Expiration", exps[:5])
                    ch = tko.option_chain(n_exp)
                    calls_df, puts_df = ch.calls.copy(), ch.puts.copy()

                    call_wall = float(calls_df.loc[calls_df["openInterest"].idxmax(), "strike"]) if not calls_df.empty and calls_df["openInterest"].fillna(0).max() > 0 else 0.0
                    put_wall = float(puts_df.loc[puts_df["openInterest"].idxmax(), "strike"]) if not puts_df.empty and puts_df["openInterest"].fillna(0).max() > 0 else 0.0
                    w1, w2 = st.columns(2)
                    w1.metric("🧱 Call Resistance Wall (Max OI)", f"${call_wall:.2f}" if call_wall else "N/A")
                    w2.metric("🛡️ Put Support Wall (Max OI)", f"${put_wall:.2f}" if put_wall else "N/A")

                    cdf = calls_df if r_side == "calls" else puts_df
                    cdf["Vol/OI"] = (cdf["volume"].fillna(0) / cdf["openInterest"].replace(0, float("nan"))).fillna(0).round(2)
                    cheap = cdf[(cdf["lastPrice"] > 0.05) & (cdf["lastPrice"] <= max_op)].copy()
                    if r_side == "calls":
                        cheap = cheap[cheap["strike"] >= cur_u * 0.98].sort_values(by=["Vol/OI", "volume"], ascending=False).head(8)
                    else:
                        cheap = cheap[cheap["strike"] <= cur_u * 1.02].sort_values(by=["Vol/OI", "volume"], ascending=False).head(8)

                    if not cheap.empty:
                        scols = [c for c in ["contractSymbol", "strike", "bid", "ask", "lastPrice", "volume", "openInterest", "Vol/OI"] if c in cheap.columns]
                        st.write(f"**🔥 Hottest Cheap {r_side.upper()} Sorted by Unusual Vol/OI (Expiry: {n_exp}):**")
                        st.dataframe(cheap[scols], use_container_width=True, hide_index=True)
            except Exception:
                st.caption("Live option chain unavailable right now (market closed or weekend).")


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
    short_map = fetch_short_floats(tuple(st.session_state.syms))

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

            short_v = short_map.get(sym, 0.0)
            pts_rsi = 25 if rsi_1d < 35 else (15 if rsi_1d < 45 else 0)
            pts_short = 25 if short_v >= 20.0 else (15 if short_v >= 12.0 else 0)
            pts_vol = 20 if vol >= 2.0 else (10 if vol >= 1.3 else 0)
            pts_trend = (10 if vwap_tag == "Above" else 0) + (5 if live_px > float(c.rolling(200).mean().iloc[-1]) else 0)
            pts_mom = (10 if macd_bull else 0) + (5 if live_px <= bb_low * 1.02 else 0)
            score = pts_rsi + pts_short + pts_vol + pts_trend + pts_mom

            if score >= 75:
                signal = "STRONG BUY"
            elif score >= 55:
                signal = "BUY"
            elif rsi_1d > 75:
                signal = "SELL"
            elif rsi_1d > 65:
                signal = "TRIM"
            else:
                signal = "HOLD"

            rows.append({
                "Symbol": sym, "Price": live_px, "Chg%": chg_pct, "vs SPY": vs_spy,
                "1D RSI": rsi_1d, "1H RSI": rsi_1h, "VWAP": vwap_tag, "Vol": vol,
                "Short %": short_v, "Score": score, "Confluence": f"{score}/100", "Signal": signal
            })
            if signal in ("STRONG BUY", "SELL"):
                send_tg_alert(f"daily_{sym}_{signal}", f"📊 {signal}: {sym} @ ${live_px:.2f} ({chg_pct:+.1f}% | Confluence {score}/100 | 1D RSI {rsi_1d:.0f})")


        except Exception:
            continue

    if not rows:
        st.warning("No stock data loaded. Click Reset Watchlist in the sidebar.")
    else:
        full_board = pd.DataFrame(rows)
        flt = st.radio("Filter Stocks", ["All Stocks", "BUY Signals", "Short Squeeze (>15%)", "SELL / TRIM Signals", "Volume Spikes (>1.5x)", "Beating SPY"], horizontal=True)
        if flt == "BUY Signals":
            board = full_board[full_board["Signal"].isin(["BUY", "STRONG BUY"])].reset_index(drop=True)
        elif flt == "Short Squeeze (>15%)":
            board = full_board[full_board["Short %"] >= 15.0].sort_values(by="Short %", ascending=False).reset_index(drop=True)
        elif flt == "SELL / TRIM Signals":
            board = full_board[full_board["Signal"].isin(["SELL", "TRIM"])].reset_index(drop=True)
        elif flt == "Volume Spikes (>1.5x)":
            board = full_board[full_board["Vol"] > 1.5].reset_index(drop=True)
        elif flt == "Beating SPY":
            board = full_board[full_board["vs SPY"] > 0].reset_index(drop=True)
        else:
            board = full_board.copy()
        if board.empty:
            st.info("No stocks match that filter right now — showing full watchlist.")
            board = full_board.copy()

        display_board = board.drop(columns=["Score"])
        palette = {"STRONG BUY": "background-color:#8B5CF6;color:white;font-weight:bold", "BUY": "background-color:#22C55E;color:white;font-weight:bold", "HOLD": "background-color:#374151;color:white", "TRIM": "background-color:#F59E0B;color:black;font-weight:bold", "SELL": "background-color:#EF4444;color:white;font-weight:bold"}
        st.caption("👇 Click the checkbox on the left of any stock to inspect its chart, news alerts, and risk plan.")
        grid = st.dataframe(display_board.style.map(lambda v: palette.get(v, ""), subset=["Signal"]).format({"Price": "${:.2f}", "Chg%": "{:+.2f}%", "vs SPY": "{:+.2f}%", "1D RSI": "{:.1f}", "1H RSI": "{:.1f}", "Vol": "{:.1f}x"}, na_rep="—"), on_select="rerun", selection_mode="single-row", use_container_width=True, hide_index=True, height=440)

        idx = grid.selection.rows[0] if grid.selection.rows else 0
        picked = board.iloc[idx]["Symbol"]
        row = board.iloc[idx]

        st.divider()
        ins_df, catalysts, risks, upside, tgt, short_str, earn_dt = fetch_intel(picked)
        final_sig = row["Signal"]
        sig_reason = f"Confluence {row['Confluence']} | 1D RSI {row['1D RSI']:.1f} | Short {row['Short %']:.1f}% | VWAP {row['VWAP']}"

        if risks and not catalysts:
            final_sig = f"🚨 NEWS SELL / CAUTION ({row['Signal']})"
            sig_reason = "Negative headline / risk flag detected — check Red Flags below before holding!"
        elif catalysts and row["Signal"] in ["BUY", "STRONG BUY", "HOLD"] and row["1D RSI"] < 65:
            final_sig = f"🚀 EARLY NEWS BUY ({row['Signal']})"
            sig_reason = "Bullish catalyst headline detected early while RSI is still below overbought!"

        if "SELL" in final_sig or "TRIM" in final_sig:
            st.error(f"### {picked} — ACTION: {final_sig}\n{sig_reason}")
        elif "BUY" in final_sig:
            st.success(f"### {picked} — ACTION: {final_sig}\n{sig_reason}")
        else:
            st.info(f"### {picked} — ACTION: {final_sig}\n{sig_reason}")

        tab_chart, tab_whatif, tab_trades = st.tabs([f"📊 {picked} Chart & Breaking News", "🔮 What-If & Position Risk Calculator", f"💼 Quick Day-Trade Log ({len(st.session_state.trades)})"])
        with tab_chart:
            tf = st.radio("Chart Timeframe", ["5m", "15m", "30m", "1H", "4H", "1D"], index=5, horizontal=True)
            if tf == "5m":
                h = yf.Ticker(picked).history(period="5d", interval="5m", prepost=include_prepost)
            elif tf == "15m":
                h = yf.Ticker(picked).history(period="5d", interval="15m", prepost=include_prepost)
            elif tf == "30m":
                h = yf.Ticker(picked).history(period="1mo", interval="30m", prepost=include_prepost)
            elif tf == "1H":
                h = yf.Ticker(picked).history(period="1mo", interval="1h", prepost=include_prepost)
            elif tf == "4H":
                h_raw = yf.Ticker(picked).history(period="3mo", interval="1h", prepost=include_prepost)
                h = h_raw.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna() if not h_raw.empty else h_raw
            else:
                h = yf.Ticker(picked).history(period="1y", interval="1d")

            if not h.empty:
                tr = pd.concat([h["High"] - h["Low"], (h["High"] - h["Close"].shift()).abs(), (h["Low"] - h["Close"].shift()).abs()], axis=1).max(axis=1)
                atr = float(tr.rolling(14).mean().iloc[-1])
                stop_px = max(0.01, row["Price"] - 1.5 * atr)
                target_px = row["Price"] + 3.0 * atr
                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Live Price", f"${row['Price']:.2f}", f"{row['Chg%']:+.2f}% today")
                m2.metric("Safe Stop-Loss", f"${stop_px:.2f}", f"ATR: ${atr:.2f}")
                m3.metric("Profit Target", f"${target_px:.2f}", "1:2 Risk/Reward")
                m4.metric("Short Float / Earnings", short_str, f"Next: {earn_dt}")
                m5.metric("1Y Wall St. Target", upside, f"Target: ${tgt:.2f}" if tgt else "No target")

                t1, t2, t3, t4 = st.columns(4)
                show_vwap = t1.checkbox("Show VWAP", value=True)
                show_bb = t2.checkbox("Show Bollinger Bands", value=True)
                show_sr = t3.checkbox("Show Support & Resistance", value=True)
                show_sma = t4.checkbox("Show Moving Averages", value=True)

                rs_s = calc_rsi(h["Close"])
                fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.60, 0.20, 0.20])
                fig.add_trace(go.Candlestick(x=h.index, open=h["Open"], high=h["High"], low=h["Low"], close=h["Close"], name="Price", increasing_line_color="#22C55E", decreasing_line_color="#EF4444"), row=1, col=1)
                if show_vwap:
                    tp = (h["High"] + h["Low"] + h["Close"]) / 3
                    vwap = (tp * h["Volume"]).groupby(h.index.date).cumsum() / h["Volume"].groupby(h.index.date).cumsum() if tf != "1D" else (tp * h["Volume"]).rolling(20).sum() / h["Volume"].rolling(20).sum()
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
                for tr_item in st.session_state.trades:
                    if tr_item["Symbol"] == picked:
                        fig.add_hline(y=tr_item["Entry"], line_dash="solid", line_color="#38BDF8", annotation_text=f"My Entry ${tr_item['Entry']:.2f}", annotation_position="top right", row=1, col=1)
                        fig.add_hline(y=tr_item["Stop"], line_dash="dot", line_color="#F59E0B", annotation_text=f"My Stop ${tr_item['Stop']:.2f}", annotation_position="bottom right", row=1, col=1)
                step_map = {"5m": pd.Timedelta(minutes=5), "15m": pd.Timedelta(minutes=15), "30m": pd.Timedelta(minutes=30), "1H": pd.Timedelta(hours=1), "4H": pd.Timedelta(hours=4), "1D": pd.Timedelta(days=1)}
                step = step_map[tf]
                for dt in rs_s[rs_s < 35].index:
                    fig.add_vrect(x0=dt, x1=dt + step, fillcolor="#22C55E", opacity=0.14, line_width=0, row=1, col=1)
                for dt in rs_s[rs_s > 70].index:
                    fig.add_vrect(x0=dt, x1=dt + step, fillcolor="#EF4444", opacity=0.14, line_width=0, row=1, col=1)
                vol_colors = ["#22C55E" if c >= o else "#EF4444" for c, o in zip(h["Close"], h["Open"])]
                fig.add_trace(go.Bar(x=h.index, y=h["Volume"], name="Volume", marker_color=vol_colors, opacity=0.75), row=2, col=1)
                fig.add_trace(go.Scatter(x=h.index, y=h["Volume"].rolling(20).mean(), name="Avg Vol (20)", line=dict(color="#F59E0B", width=1.3)), row=2, col=1)
                macd_line = h["Close"].ewm(span=12, adjust=False).mean() - h["Close"].ewm(span=26, adjust=False).mean()
                sig_line = macd_line.ewm(span=9, adjust=False).mean()
                macd_hist = macd_line - sig_line
                hist_colors = ["#22C55E" if v >= 0 else "#EF4444" for v in macd_hist]
                fig.add_trace(go.Bar(x=h.index, y=macd_hist, name="MACD Hist", marker_color=hist_colors, opacity=0.7), row=3, col=1)
                fig.add_trace(go.Scatter(x=h.index, y=macd_line, name="MACD", line=dict(color="#38BDF8", width=1.4)), row=3, col=1)
                fig.add_trace(go.Scatter(x=h.index, y=sig_line, name="Signal", line=dict(color="#F59E0B", width=1.4)), row=3, col=1)
                fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
                fig.update_layout(height=640, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=20, b=0), legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0))
                fig.update_yaxes(title_text="Price ($)", row=1, col=1)
                fig.update_yaxes(title_text="Volume", row=2, col=1)
                fig.update_yaxes(title_text="MACD", row=3, col=1)
                st.plotly_chart(fig, use_container_width=True)
            else:
                stop_px = max(0.01, row["Price"] * 0.92)

            c1, c2, c3 = st.columns(3)
            with c1:
                st.subheader("🟢 Positive News & Catalysts")
                for x in catalysts[:6]:
                    st.markdown(x)
                if not catalysts:
                    st.caption("No positive catalyst headlines right now.")
            with c2:
                st.subheader("🔴 Negative News & Red Flags")
                for x in risks[:6]:
                    st.markdown(x)
                if not risks:
                    st.caption("No negative news or dilution warnings found.")
            with c3:
                st.subheader("👔 Real Insider Buys / Sells")
                if not ins_df.empty:
                    st.dataframe(ins_df, use_container_width=True, hide_index=True)
                else:
                    st.caption("No recent paid insider buys or sales.")

        with tab_whatif:
            st.subheader(f"🎯 Safe Position Size Calculator for {picked}")
            p1, p2, p3, p4 = st.columns(4)
            acct_size = p1.number_input("Total Account Balance ($)", min_value=100, value=10000, step=500)
            risk_pct = p2.number_input("Max Risk Per Trade (%)", min_value=0.25, max_value=10.0, value=1.0, step=0.25)
            risk_per_share = max(0.01, row["Price"] - stop_px)
            rec_shares = int((acct_size * (risk_pct / 100)) // risk_per_share)
            p3.metric("Recommended Shares", f"{rec_shares:,} Shares", f"Total Cost: ${rec_shares * row['Price']:,.2f}")
            p4.metric("Max Loss at Stop", f"-${rec_shares * risk_per_share:,.2f}", f"Stop Price: ${stop_px:.2f}")

            st.divider()
            st.subheader(f"🔮 What-If Price Scenario Simulator ({picked})")
            w1, w2, w3 = st.columns(3)
            shares_held = w1.number_input("Simulated Shares", min_value=1, value=max(1, rec_shares), step=10, key=f"wi_sh_{picked}")
            what_if_pct = w2.slider("What-If Move (%) — e.g. +100% Good News or -40% Bad News", -80, 300, 50, 5, key=f"wi_sl_{picked}")
            sim_price = row["Price"] * (1 + what_if_pct / 100)
            w3.metric("Future Price", f"${sim_price:.2f} ({what_if_pct:+d}%)", f"Profit / Loss: ${(sim_price - row['Price']) * shares_held:+,.2f}")

        with tab_trades:
            st.subheader("💼 Log a Quick Day-Trade (Saved in URL)")
            t_col1, t_col2, t_col3, t_col4, t_col5 = st.columns([1.2, 1, 1, 1, 1])
            t_sym = t_col1.selectbox("Ticker", st.session_state.syms, index=st.session_state.syms.index(picked) if picked in st.session_state.syms else 0)
            def_px = float(price_map.get(t_sym, row["Price"]))
            t_sh = t_col2.number_input("Shares", min_value=1, value=max(1, rec_shares), step=10, key=f"tr_sh_{t_sym}")
            t_ent = t_col3.number_input("Entry ($)", min_value=0.01, value=def_px, step=0.05, format="%.2f", key=f"tr_ent_{t_sym}")
            t_stp = t_col4.number_input("Stop ($)", min_value=0.01, value=float(max(0.01, def_px * 0.92)), step=0.05, format="%.2f", key=f"tr_stp_{t_sym}")
            if t_col5.button("Save Trade", use_container_width=True):
                st.session_state.trades.append({"Symbol": t_sym, "Shares": int(t_sh), "Entry": float(t_ent), "Stop": float(t_stp)})
                save_trades(st.session_state.trades)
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
                    t_rows.append({"Symbol": s_name, "Shares": tr_item["Shares"], "Entry": tr_item["Entry"], "Live Price": cur_p, "Stop-Loss": tr_item["Stop"], "Distance to Stop": to_stop, "Open P&L ($)": pnl_d, "Open P&L (%)": pnl_p})
                t_df = pd.DataFrame(t_rows)
                st.metric("Total Open Unrealized P&L", f"${tot_pnl:+,.2f}")
                st.dataframe(t_df.style.format({"Entry": "${:.2f}", "Live Price": "${:.2f}", "Stop-Loss": "${:.2f}", "Distance to Stop": "{:+.1f}%", "Open P&L ($)": "${:+,.2f}", "Open P&L (%)": "{:+.2f}%"}), use_container_width=True, hide_index=True)
                if st.button("Clear All Open Trades"):
                    st.session_state.trades = []
                    save_trades([])
                    st.rerun()
            else:
                st.info("No day-trades logged yet. Add a trade above to see live P&L and draw Entry/Stop lines onto your chart.")

wait_sec = refresh_map[refresh_opt]
if wait_sec > 0:
    time.sleep(wait_sec)
    st.rerun()
