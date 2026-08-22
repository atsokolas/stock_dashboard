# Stock Dashboard

Interactive stock dashboard (Streamlit + Plotly + yfinance) with live-data
fallbacks, plus a weekly PDF tracker and a Shopify financials workbook builder.

## Run locally

```bash
pip install -r requirements.txt
streamlit run interactive_stock_dashboard.py
```

## Deploy free (Streamlit Community Cloud)

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. **New app** → repo `atsokolas/stock_dashboard` → branch `main` → main file
   `interactive_stock_dashboard.py` → Deploy.
3. Copy the app URL (e.g. `https://<something>.streamlit.app`).

The included `.streamlit/config.toml` gives it a Tokyo Night dark theme.

## Use inside Omarchy Quattro on your iPad

This dashboard is the **Stocks** app of the
[Omarchy Quattro iPad desktop](https://github.com/atsokolas/personal_app_store).
After deploying, open the desktop's **Settings** and paste the app URL into
**Stock dashboard URL** — the Stocks window then embeds it (chrome-less, via
Streamlit's `?embed=true`).
