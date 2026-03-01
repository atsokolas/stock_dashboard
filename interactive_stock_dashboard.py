from __future__ import annotations

from datetime import UTC, datetime, timedelta
import io
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
import yfinance as yf

DEFAULT_TICKERS = [
    "TSLA",
    "MC.PA",
    "FNKO",
    "MALRY",
    "WMT",
    "RMS.PA",
    "LCID",
    "RIVN",
    "TSMC34.SA",
    "META",
    "DHR",
    "SPOT",
    "BRK-B",
    "PLTR",
    "BCUCY",
    "BYDDY",
    "SNOW",
    "SHOP",
    "NVDA",
    "AMZN",
    "DIS",
    "NET",
    "MSFT",
    "COST",
    "AAPL",
]

INDICES = ["^GSPC", "^DJI", "^IXIC", "^FTSE", "^GDAXI", "^N225", "^HSI", "^VIX"]
PERIOD_OPTIONS = ["6mo", "1y", "2y", "5y"]
LIVE_PROVIDER_OPTIONS = ["Auto (Yahoo -> Stooq)", "Yahoo only", "Stooq only"]

DEFAULT_SELECTION_COUNT = 10
LIVE_CACHE_TTL_SECONDS = 180
FUNDAMENTALS_CACHE_TTL_SECONDS = 1800

STOOQ_SYMBOL_OVERRIDES = {
    "^GSPC": "^spx",
    "^DJI": "^dji",
    "^IXIC": "^ndq",
    "^FTSE": "^ukx",
    "^GDAXI": "^dax",
    "^N225": "^nkx",
    "^HSI": "^hsi",
    "^VIX": "^vix",
    "MC.PA": "mc.fr",
    "RMS.PA": "rms.fr",
    "TSMC34.SA": "tsm34.br",
    "BRK-B": "brk-b.us",
}

SUFFIX_TO_STOOQ_MARKET = {
    "PA": "fr",
    "SA": "br",
    "L": "uk",
    "AX": "au",
    "TO": "ca",
    "DE": "de",
    "SW": "sw",
}


def inject_styles() -> None:
    st.markdown(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap');

            :root {
                --bg-top: #071625;
                --bg-bottom: #02060d;
                --panel: rgba(16, 25, 38, 0.78);
                --panel-border: rgba(103, 156, 212, 0.26);
                --text-main: #edf4ff;
                --text-muted: #9fb3cd;
                --accent: #57b5ff;
                --up: #34d399;
                --down: #fb7185;
            }

            .stApp {
                background:
                    radial-gradient(circle at 20% 0%, rgba(62, 124, 181, 0.20), transparent 40%),
                    radial-gradient(circle at 85% 10%, rgba(90, 205, 171, 0.12), transparent 33%),
                    linear-gradient(165deg, var(--bg-top), var(--bg-bottom));
                color: var(--text-main);
                font-family: 'IBM Plex Sans', system-ui, sans-serif;
            }

            h1, h2, h3, .hero-title {
                font-family: 'Space Grotesk', system-ui, sans-serif;
                letter-spacing: -0.01em;
            }

            .hero-wrap {
                border: 1px solid var(--panel-border);
                border-radius: 18px;
                padding: 18px 20px;
                background: linear-gradient(145deg, rgba(13, 26, 41, 0.82), rgba(10, 17, 28, 0.70));
                backdrop-filter: blur(6px);
                margin-bottom: 14px;
            }

            .hero-kicker {
                color: #7fd1ff;
                font-size: 0.82rem;
                text-transform: uppercase;
                letter-spacing: 0.08em;
                font-weight: 600;
                margin-bottom: 5px;
            }

            .hero-title {
                margin: 0;
                font-size: 2.15rem;
                color: #f3f8ff;
            }

            .hero-sub {
                margin: 7px 0 0;
                color: var(--text-muted);
                font-size: 0.97rem;
            }

            .kpi-card {
                border: 1px solid var(--panel-border);
                border-radius: 14px;
                padding: 12px 14px;
                background: var(--panel);
                min-height: 108px;
                box-shadow: 0 18px 42px rgba(5, 10, 16, 0.35);
            }

            .kpi-label {
                color: var(--text-muted);
                font-size: 0.78rem;
                margin: 0;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                font-weight: 600;
            }

            .kpi-value {
                margin: 8px 0 4px;
                font-size: 1.58rem;
                font-weight: 700;
                color: #f4f9ff;
            }

            .kpi-meta {
                margin: 0;
                font-size: 0.8rem;
                color: #a7bdd7;
            }

            .up-text { color: var(--up); }
            .down-text { color: var(--down); }

            .diag-box {
                border: 1px solid rgba(251, 113, 133, 0.45);
                border-radius: 12px;
                padding: 12px 14px;
                background: rgba(47, 10, 17, 0.32);
                color: #ffd6df;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def normalize_index(data: pd.DataFrame) -> pd.DataFrame:
    result = data.copy()
    result.index = pd.to_datetime(result.index)
    if getattr(result.index, "tz", None) is not None:
        result.index = result.index.tz_localize(None)
    return result.sort_index()


def calculate_performance_metrics(data: pd.DataFrame) -> dict[str, float]:
    data = normalize_index(data)
    current_price = float(data["Close"].iloc[-1])

    today = data.index[-1]
    start_of_week = today - timedelta(days=today.weekday())
    weekly_slice = data.loc[data.index >= start_of_week, "Close"]
    week_start_price = float(weekly_slice.iloc[0]) if not weekly_slice.empty else float(data["Close"].iloc[0])

    current_quarter = (today.month - 1) // 3 + 1
    quarter_start_month = (current_quarter - 1) * 3 + 1
    start_of_quarter = datetime(today.year, quarter_start_month, 1)
    quarter_idx = data.index.searchsorted(start_of_quarter)
    if quarter_idx >= len(data):
        quarter_idx = 0
    quarter_start_price = float(data["Close"].iloc[quarter_idx])

    year_start_price = float(data["Close"].iloc[0])

    return {
        "current_price": current_price,
        "week_start_price": week_start_price,
        "week_change_pct": ((current_price - week_start_price) / week_start_price) * 100,
        "quarter_start_price": quarter_start_price,
        "quarter_change_pct": ((current_price - quarter_start_price) / quarter_start_price) * 100,
        "year_start_price": year_start_price,
        "year_change_pct": ((current_price - year_start_price) / year_start_price) * 100,
    }


def period_to_days(period: str) -> int:
    return {"6mo": 126, "1y": 252, "2y": 504, "5y": 1260}[period]


def generate_demo_history(ticker: str, period: str) -> pd.DataFrame:
    days = period_to_days(period)
    idx = pd.bdate_range(end=pd.Timestamp.now().normalize(), periods=days)

    seed = (abs(hash(ticker)) + int(datetime.now(UTC).timestamp() // 300)) % (2**32)
    rng = np.random.default_rng(seed)

    drift = rng.uniform(0.00012, 0.0011)
    volatility = rng.uniform(0.008, 0.02)
    returns = rng.normal(loc=drift, scale=volatility, size=len(idx))

    base_price = rng.uniform(25.0, 320.0)
    close = base_price * np.exp(np.cumsum(returns))

    return pd.DataFrame({"Close": close}, index=idx)


@st.cache_data(ttl=LIVE_CACHE_TTL_SECONDS, show_spinner=False)
def download_prices_batch_cached(tickers: tuple[str, ...], period: str) -> pd.DataFrame:
    return yf.download(
        tickers=list(tickers),
        period=period,
        group_by="ticker",
        auto_adjust=False,
        progress=False,
        threads=False,
    )


def parse_yahoo_batch(raw: pd.DataFrame, tickers: list[str]) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    history_map: dict[str, pd.DataFrame] = {}
    errors: dict[str, str] = {}

    if raw.empty:
        return history_map, {ticker: "No rows returned from Yahoo batch download" for ticker in tickers}

    is_multi = isinstance(raw.columns, pd.MultiIndex)
    first_ticker = tickers[0] if tickers else ""

    for ticker in tickers:
        if is_multi:
            if ticker not in raw.columns.get_level_values(0):
                errors[ticker] = "Ticker missing from Yahoo batch response"
                continue
            frame = raw[ticker].copy()
        else:
            if ticker != first_ticker:
                errors[ticker] = "Ticker missing from single-ticker Yahoo response"
                continue
            frame = raw.copy()

        if "Close" not in frame.columns:
            errors[ticker] = "Close column missing from Yahoo response"
            continue

        close_only = frame[["Close"]].dropna()
        if close_only.empty:
            errors[ticker] = "No close prices returned from Yahoo"
            continue

        history_map[ticker] = normalize_index(close_only)

    return history_map, errors


def fetch_yahoo_histories(tickers: list[str], period: str) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    if not tickers:
        return {}, {}

    try:
        raw = download_prices_batch_cached(tuple(tickers), period)
    except Exception as exc:
        message = f"Yahoo error: {type(exc).__name__}: {exc}"
        return {}, {ticker: message for ticker in tickers}

    return parse_yahoo_batch(raw, tickers)


def to_stooq_symbol(ticker: str) -> str | None:
    upper = ticker.upper()
    if upper in STOOQ_SYMBOL_OVERRIDES:
        return STOOQ_SYMBOL_OVERRIDES[upper]

    if upper.startswith("^"):
        return None

    if "." in upper:
        base, suffix = upper.split(".", 1)
        market = SUFFIX_TO_STOOQ_MARKET.get(suffix)
        if market is None:
            return None
        return f"{base.lower()}.{market}"

    return f"{upper.lower()}.us"


def fetch_stooq_one(ticker: str, period: str) -> tuple[pd.DataFrame | None, str | None]:
    symbol = to_stooq_symbol(ticker)
    if symbol is None:
        return None, "No Stooq symbol mapping available"

    url = f"https://stooq.com/q/d/l/?s={symbol}&i=d"
    try:
        response = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0"})
    except Exception as exc:
        return None, f"Stooq request error: {type(exc).__name__}: {exc}"

    if response.status_code != 200:
        return None, f"Stooq HTTP {response.status_code}"

    text = response.text.strip()
    if not text or "No data" in text:
        return None, f"No rows returned from Stooq for symbol {symbol}"

    try:
        data = pd.read_csv(io.StringIO(text))
    except Exception as exc:
        return None, f"Stooq parse error: {type(exc).__name__}: {exc}"

    if data.empty or "Date" not in data.columns or "Close" not in data.columns:
        return None, f"Invalid Stooq payload for symbol {symbol}"

    data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    data = data.dropna(subset=["Date", "Close"]).sort_values("Date")
    if data.empty:
        return None, f"No valid close prices from Stooq for symbol {symbol}"

    close_df = data.set_index("Date")[["Close"]]
    close_df = close_df.tail(period_to_days(period))

    if close_df.empty:
        return None, f"No rows in requested period from Stooq for symbol {symbol}"

    close_df["Close"] = pd.to_numeric(close_df["Close"], errors="coerce")
    close_df = close_df.dropna(subset=["Close"])
    if close_df.empty:
        return None, f"Close prices non-numeric from Stooq for symbol {symbol}"

    return normalize_index(close_df), None


@st.cache_data(ttl=LIVE_CACHE_TTL_SECONDS, show_spinner=False)
def fetch_stooq_histories_cached(tickers: tuple[str, ...], period: str) -> tuple[dict[str, pd.DataFrame], dict[str, str]]:
    history_map: dict[str, pd.DataFrame] = {}
    errors: dict[str, str] = {}

    for ticker in tickers:
        history, err = fetch_stooq_one(ticker, period)
        if err is not None:
            errors[ticker] = err
            continue
        history_map[ticker] = history

    return history_map, errors


def fetch_live_histories(
    tickers: list[str], period: str, provider_mode: str
) -> tuple[dict[str, pd.DataFrame], dict[str, str], dict[str, str]]:
    if not tickers:
        return {}, {}, {}

    if provider_mode == "Yahoo only":
        history, errors = fetch_yahoo_histories(tickers, period)
        sources = {ticker: "Yahoo" for ticker in history}
        return history, sources, errors

    if provider_mode == "Stooq only":
        history, errors = fetch_stooq_histories_cached(tuple(tickers), period)
        sources = {ticker: "Stooq" for ticker in history}
        return history, sources, errors

    yahoo_history, yahoo_errors = fetch_yahoo_histories(tickers, period)
    missing = [ticker for ticker in tickers if ticker not in yahoo_history]
    stooq_history, stooq_errors = fetch_stooq_histories_cached(tuple(missing), period)

    final_history = dict(yahoo_history)
    final_sources = {ticker: "Yahoo" for ticker in yahoo_history}

    for ticker, hist in stooq_history.items():
        final_history[ticker] = hist
        final_sources[ticker] = "Stooq"

    errors: dict[str, str] = {}
    for ticker in tickers:
        if ticker in final_history:
            continue
        y_err = yahoo_errors.get(ticker, "No Yahoo data")
        s_err = stooq_errors.get(ticker, "No Stooq data")
        errors[ticker] = f"Yahoo: {y_err} | Stooq: {s_err}"

    return final_history, final_sources, errors


@st.cache_data(ttl=FUNDAMENTALS_CACHE_TTL_SECONDS, show_spinner=False)
def fetch_trailing_eps_cached(tickers: tuple[str, ...]) -> dict[str, float | None]:
    eps_map: dict[str, float | None] = {}
    for ticker in tickers:
        try:
            info = yf.Ticker(ticker).info
            eps_value = info.get("trailingEps")
            eps_map[ticker] = float(eps_value) if eps_value is not None else None
        except Exception:
            eps_map[ticker] = None
    return eps_map


def parse_number(raw: str) -> float | None:
    value = raw.strip().replace("\xa0", " ").replace(" ", "")
    if value in {"", "-", "N/D"}:
        return None
    value = value.replace("%", "")

    if "," in value and "." in value:
        if value.rfind(",") > value.rfind("."):
            value = value.replace(".", "").replace(",", ".")
        else:
            value = value.replace(",", "")
    elif "," in value:
        value = value.replace(",", ".")

    try:
        return float(value)
    except Exception:
        return None


def fetch_stooq_fundamentals_one(stooq_symbol: str) -> tuple[float | None, float | None]:
    try:
        response = requests.get(
            f"https://stooq.com/q/g/?s={stooq_symbol}",
            timeout=12,
            headers={"User-Agent": "Mozilla/5.0"},
        )
    except Exception:
        return None, None

    if response.status_code != 200:
        return None, None

    html = response.text

    pe_match = re.search(r"C/Z.*?</td><td[^>]*>([^<]+)</td>", html, re.S)
    eps_match = re.search(r"EPS\s*</font>.*?</td><td[^>]*>([^<]+)</td>", html, re.S)

    pe_value = parse_number(pe_match.group(1)) if pe_match else None
    eps_value = parse_number(eps_match.group(1)) if eps_match else None
    return pe_value, eps_value


@st.cache_data(ttl=FUNDAMENTALS_CACHE_TTL_SECONDS, show_spinner=False)
def fetch_stooq_fundamentals_cached(stooq_symbols: tuple[str, ...]) -> dict[str, dict[str, float | None]]:
    results: dict[str, dict[str, float | None]] = {}
    for symbol in stooq_symbols:
        pe_value, eps_value = fetch_stooq_fundamentals_one(symbol)
        results[symbol] = {"pe": pe_value, "eps": eps_value}
    return results


def style_change_column(values: pd.Series) -> list[str]:
    styles = []
    for value in values:
        if pd.isna(value):
            styles.append("")
        elif value > 0:
            styles.append("color: #34d399; font-weight: 700")
        elif value < 0:
            styles.append("color: #fb7185; font-weight: 700")
        else:
            styles.append("")
    return styles


def render_hero() -> None:
    st.markdown(
        """
        <div class="hero-wrap">
            <div class="hero-kicker">Live + Interactive Equity Monitoring</div>
            <h1 class="hero-title">Stock Control Room</h1>
            <p class="hero-sub">Live mode now supports a dual-route pull: Yahoo first, then Stooq fallback before demo data.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_cards(summary_df: pd.DataFrame) -> None:
    if summary_df.empty:
        return

    total = len(summary_df)
    gainers_week = int((summary_df["Week Change %"] > 0).sum())
    losers_week = int((summary_df["Week Change %"] < 0).sum())
    avg_year = summary_df["Year Change %"].mean()
    best_idx = summary_df["Year Change %"].idxmax()
    best_ticker = summary_df.loc[best_idx, "Ticker"]

    avg_cls = "up-text" if avg_year >= 0 else "down-text"

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f"""
        <div class="kpi-card">
            <p class="kpi-label">Tickers Loaded</p>
            <p class="kpi-value">{total}</p>
            <p class="kpi-meta">Across equities + indices</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"""
        <div class="kpi-card">
            <p class="kpi-label">Week Breadth</p>
            <p class="kpi-value">{gainers_week} / {total}</p>
            <p class="kpi-meta">Gainers vs universe ({losers_week} red)</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c3.markdown(
        f"""
        <div class="kpi-card">
            <p class="kpi-label">Average 1Y Return</p>
            <p class="kpi-value {avg_cls}">{avg_year:.2f}%</p>
            <p class="kpi-meta">Mean across visible symbols</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c4.markdown(
        f"""
        <div class="kpi-card">
            <p class="kpi-label">Top 1Y Leader</p>
            <p class="kpi-value">{best_ticker}</p>
            <p class="kpi-meta">Best yearly performer</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="Stock Control Room", page_icon="chart_with_upwards_trend", layout="wide")
    inject_styles()
    render_hero()

    st.sidebar.header("Data + Layout")
    data_mode = st.sidebar.radio("Data source", ["Live data", "Demo data"], index=0)
    provider_mode = st.sidebar.selectbox(
        "Live provider",
        LIVE_PROVIDER_OPTIONS,
        index=0,
        disabled=data_mode != "Live data",
    )

    fallback_to_demo = st.sidebar.checkbox("Auto fallback to demo when live fails", value=True)
    period = st.sidebar.selectbox("History window", PERIOD_OPTIONS, index=1)

    include_indices = st.sidebar.checkbox("Include market indices", value=True)
    default_universe = DEFAULT_TICKERS + INDICES if include_indices else DEFAULT_TICKERS
    default_selection = default_universe[: min(DEFAULT_SELECTION_COUNT, len(default_universe))]
    max_live_cap = min(30, len(default_universe))

    if "ticker_selection" not in st.session_state:
        st.session_state.ticker_selection = list(default_selection)
    if "max_live_symbols" not in st.session_state:
        st.session_state.max_live_symbols = min(12, max_live_cap)
    if "auto_sync_live_cap" not in st.session_state:
        st.session_state.auto_sync_live_cap = False
    if "load_fundamentals_enabled" not in st.session_state:
        st.session_state.load_fundamentals_enabled = True
    if "fundamentals_cap" not in st.session_state:
        st.session_state.fundamentals_cap = min(12, max_live_cap)

    st.session_state.ticker_selection = [
        ticker for ticker in st.session_state.ticker_selection if ticker in default_universe
    ]
    if not st.session_state.ticker_selection:
        st.session_state.ticker_selection = list(default_selection)

    if st.sidebar.button("Display all symbols"):
        st.session_state.ticker_selection = list(default_universe)
        st.session_state.max_live_symbols = max_live_cap
        st.rerun()

    selected_tickers = st.sidebar.multiselect("Tickers", options=default_universe, key="ticker_selection")

    st.sidebar.checkbox(
        "Auto-sync live cap to selection",
        key="auto_sync_live_cap",
        disabled=data_mode != "Live data",
        help="When enabled, live cap follows the number of selected symbols (up to 30).",
    )

    if st.session_state.auto_sync_live_cap:
        st.session_state.max_live_symbols = min(max_live_cap, max(3, len(selected_tickers)))

    if st.session_state.max_live_symbols > max_live_cap:
        st.session_state.max_live_symbols = max_live_cap
    if st.session_state.max_live_symbols < 3:
        st.session_state.max_live_symbols = 3
    if st.session_state.fundamentals_cap > max_live_cap:
        st.session_state.fundamentals_cap = max_live_cap
    if st.session_state.fundamentals_cap < 1:
        st.session_state.fundamentals_cap = 1

    max_live_symbols = st.sidebar.slider(
        "Max live symbols per refresh",
        min_value=3,
        max_value=max_live_cap,
        step=1,
        key="max_live_symbols",
        help="Caps live requests in one run to reduce rate-limiting risk.",
        disabled=data_mode != "Live data",
    )

    load_fundamentals = st.sidebar.checkbox(
        "Load EPS/P-E fundamentals",
        key="load_fundamentals_enabled",
        disabled=data_mode != "Live data",
    )
    fundamentals_cap = st.sidebar.slider(
        "Fundamentals symbol cap",
        min_value=1,
        max_value=max_live_cap,
        step=1,
        key="fundamentals_cap",
        disabled=(data_mode != "Live data") or (not load_fundamentals),
    )

    if st.sidebar.button("Hard refresh (clear cache)"):
        st.cache_data.clear()
        st.rerun()

    if not selected_tickers:
        st.warning("Select at least one ticker.")
        return

    st.caption(f"Last refresh attempt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    if data_mode == "Live data" and not load_fundamentals:
        st.info("Enable `Load EPS/P-E fundamentals` in the sidebar to populate TTM EPS and P/E columns.")

    rows: list[dict[str, object]] = []
    history_map: dict[str, pd.DataFrame] = {}
    errors: list[dict[str, str]] = []
    eps_map: dict[str, float | None] = {}
    pe_map: dict[str, float | None] = {}

    with st.spinner("Building dashboard data..."):
        live_targets = selected_tickers[:max_live_symbols]
        capped_out = selected_tickers[max_live_symbols:]

        live_history_map: dict[str, pd.DataFrame] = {}
        live_sources: dict[str, str] = {}
        live_errors: dict[str, str] = {}

        if data_mode == "Live data":
            live_history_map, live_sources, live_errors = fetch_live_histories(live_targets, period, provider_mode)

            for ticker, message in live_errors.items():
                errors.append({"Ticker": ticker, "Error": message})

            for ticker in capped_out:
                errors.append(
                    {
                        "Ticker": ticker,
                        "Error": f"Skipped live fetch due cap ({max_live_symbols} symbols per refresh)",
                    }
                )

            if load_fundamentals and live_history_map:
                eps_targets = [
                    ticker
                    for ticker in live_history_map
                    if live_sources.get(ticker) == "Yahoo"
                ][:fundamentals_cap]
                if eps_targets:
                    eps_map = fetch_trailing_eps_cached(tuple(eps_targets))

                stooq_targets = [
                    ticker
                    for ticker in live_history_map
                    if live_sources.get(ticker) == "Stooq"
                ][:fundamentals_cap]
                stooq_symbol_by_ticker: dict[str, str] = {}
                for ticker in stooq_targets:
                    symbol = to_stooq_symbol(ticker)
                    if symbol:
                        stooq_symbol_by_ticker[ticker] = symbol

                if stooq_symbol_by_ticker:
                    stooq_fundamentals = fetch_stooq_fundamentals_cached(
                        tuple(stooq_symbol_by_ticker.values())
                    )
                    for ticker, symbol in stooq_symbol_by_ticker.items():
                        values = stooq_fundamentals.get(symbol, {})
                        if values.get("eps") is not None:
                            eps_map[ticker] = values["eps"]
                        if values.get("pe") is not None:
                            pe_map[ticker] = values["pe"]

        for ticker in selected_tickers:
            source = "Demo"
            trailing_eps: float | None = None

            if data_mode == "Live data":
                if ticker in live_history_map:
                    history = live_history_map[ticker]
                    source = f"Live ({live_sources.get(ticker, 'Unknown')})"
                elif fallback_to_demo:
                    history = generate_demo_history(ticker, period)
                    source = "Demo fallback"
                else:
                    continue
                trailing_eps = eps_map.get(ticker)
            else:
                history = generate_demo_history(ticker, period)

            if history.empty:
                continue

            metrics = calculate_performance_metrics(history)
            pe_ratio = pe_map.get(ticker)
            if trailing_eps is not None and trailing_eps > 0:
                pe_ratio = pe_ratio if pe_ratio is not None else (metrics["current_price"] / trailing_eps)
            elif pe_ratio is not None and pe_ratio > 0:
                trailing_eps = metrics["current_price"] / pe_ratio

            rows.append(
                {
                    "Ticker": ticker,
                    "Source": source,
                    "Current Price": metrics["current_price"],
                    "TTM EPS": trailing_eps,
                    "P/E Ratio": pe_ratio,
                    "Week Start": metrics["week_start_price"],
                    "Week Change %": metrics["week_change_pct"],
                    "Quarter Start": metrics["quarter_start_price"],
                    "Quarter Change %": metrics["quarter_change_pct"],
                    "Year Start": metrics["year_start_price"],
                    "Year Change %": metrics["year_change_pct"],
                }
            )
            history_map[ticker] = history

    if not rows:
        st.markdown(
            """
            <div class="diag-box">
                <strong>Data pull failed for all selected tickers.</strong><br/>
                Live providers did not return usable rows for the selected symbols.
                Check Diagnostics for provider-level error details.
            </div>
            """,
            unsafe_allow_html=True,
        )
        if errors:
            st.dataframe(pd.DataFrame(errors), width="stretch")
        return

    summary_df = pd.DataFrame(rows).sort_values(by="Ticker").reset_index(drop=True)

    for col in ["Current Price", "TTM EPS", "P/E Ratio", "Week Start", "Quarter Start", "Year Start"]:
        summary_df[col] = pd.to_numeric(summary_df[col], errors="coerce")

    render_kpi_cards(summary_df)

    if errors and data_mode == "Live data":
        st.warning(f"{len(errors)} symbols were not live in this run. See Diagnostics for exact provider errors.")

    tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Performance", "Chart Studio", "Diagnostics"])

    with tab1:
        styled = (
            summary_df.style.format(
                {
                    "Current Price": "${:,.2f}",
                    "TTM EPS": "${:,.2f}",
                    "P/E Ratio": "{:,.2f}",
                    "Week Start": "${:,.2f}",
                    "Week Change %": "{:.2f}%",
                    "Quarter Start": "${:,.2f}",
                    "Quarter Change %": "{:.2f}%",
                    "Year Start": "${:,.2f}",
                    "Year Change %": "{:.2f}%",
                },
                na_rep="N/A",
            )
            .apply(style_change_column, subset=["Week Change %"])
            .apply(style_change_column, subset=["Quarter Change %"])
            .apply(style_change_column, subset=["Year Change %"])
        )
        st.dataframe(styled, width="stretch")

    with tab2:
        perf_df = summary_df.sort_values(by="Year Change %", ascending=False)
        fig = px.bar(
            perf_df,
            x="Ticker",
            y="Year Change %",
            color="Year Change %",
            color_continuous_scale=["#fb7185", "#2a3f5f", "#34d399"],
            title="Yearly performance across selected universe",
        )
        fig.update_layout(margin={"l": 20, "r": 20, "t": 60, "b": 20}, plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch")

        pe_ranked = summary_df.dropna(subset=["P/E Ratio"]).sort_values(by="P/E Ratio", ascending=True)
        if pe_ranked.empty:
            st.info("No P/E ratio values were available for the active set.")
        else:
            st.subheader("P/E ranking (low to high)")
            st.dataframe(
                pe_ranked[["Ticker", "Source", "Current Price", "TTM EPS", "P/E Ratio"]].style.format(
                    {
                        "Current Price": "${:,.2f}",
                        "TTM EPS": "${:,.2f}",
                        "P/E Ratio": "{:,.2f}",
                    },
                    na_rep="N/A",
                ),
                width="stretch",
            )

    with tab3:
        chosen = st.selectbox("Ticker", options=list(history_map.keys()))
        show_ma = st.checkbox("Show 20D and 50D moving averages", value=True)

        chart_df = normalize_index(history_map[chosen].copy())

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=chart_df.index,
                y=chart_df["Close"],
                mode="lines",
                name="Close",
                line={"color": "#57b5ff", "width": 2.6},
            )
        )

        if show_ma:
            ma20 = chart_df["Close"].rolling(20).mean()
            ma50 = chart_df["Close"].rolling(50).mean()
            fig.add_trace(
                go.Scatter(
                    x=chart_df.index,
                    y=ma20,
                    mode="lines",
                    name="MA 20",
                    line={"color": "#f8a94a", "width": 1.8},
                )
            )
            fig.add_trace(
                go.Scatter(
                    x=chart_df.index,
                    y=ma50,
                    mode="lines",
                    name="MA 50",
                    line={"color": "#c084fc", "width": 1.8},
                )
            )

        fig.update_layout(
            title=f"{chosen} price history ({period})",
            template="plotly_dark",
            hovermode="x unified",
            legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
            margin={"l": 20, "r": 20, "t": 60, "b": 20},
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig, width="stretch")

    with tab4:
        st.subheader("Fetch diagnostics")
        source_counts = summary_df["Source"].value_counts()

        c1, c2, c3 = st.columns(3)
        c1.metric("Live (Yahoo)", int(source_counts.get("Live (Yahoo)", 0)))
        c2.metric("Live (Stooq)", int(source_counts.get("Live (Stooq)", 0)))
        c3.metric("Demo fallback", int(source_counts.get("Demo fallback", 0)))

        if errors:
            st.dataframe(pd.DataFrame(errors), width="stretch")
        else:
            st.success("No fetch errors in this run.")


if __name__ == "__main__":
    main()
