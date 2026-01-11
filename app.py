import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import os

from scraper.news_scraper import scrape_all_news
from risk_engine.sentiment import analyze_sentiment
from risk_engine.scoring import compute_risk_scores
from st_aggrid import AgGrid

st.set_page_config(
    page_title="Wholesale Credit Risk EWS",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

FINANCIALS_PATH = "data/financials.csv"
PROCESSED_NEWS_PATH = "data/processed_news.csv"
RAW_NEWS_PATH = "data/raw_news.csv"

st.markdown("""
<style>
.stApp { background-color:#ffffff; }
.stSidebar { background:white; }
div[data-baseweb="select"] > div,
.stDateInput input {
    background:white !important;
    color:black !important;
}
</style>
""", unsafe_allow_html=True)

if not os.path.exists(PROCESSED_NEWS_PATH) or not os.path.exists(FINANCIALS_PATH):
    st.error("Missing data files. Run scrapers first.")
    st.stop()

news = pd.read_csv(PROCESSED_NEWS_PATH)
news.columns = news.columns.str.lower().str.replace(" ", "_")
news["published_date"] = pd.to_datetime(news["published_date"], errors="coerce")

fin = pd.read_csv(FINANCIALS_PATH)
fin.columns = fin.columns.str.lower().str.replace(" ", "_")

companies = sorted(fin["company"].dropna().unique())

st.sidebar.title("🛡️ WCR Controls")

company = st.sidebar.selectbox("Select Company", companies)

date_range = st.sidebar.date_input(
    "News Date Range",
    value=(datetime.now() - timedelta(days=30), datetime.now())
)

alert_threshold = st.sidebar.slider(
    "Send Alert if Overall Risk > (%)", 30, 90, 60
)

if st.sidebar.button("Refresh & Load New Data", type="primary"):
    with st.spinner("Refreshing data..."):
        scrape_all_news(force_refresh=True)
        raw = pd.read_csv(RAW_NEWS_PATH)
        processed = analyze_sentiment(raw)
        processed.to_csv(PROCESSED_NEWS_PATH, index=False)
        risk_df = compute_risk_scores(processed, fin)
        risk_df.to_csv("data/risk_scores.csv", index=False)
    st.success("Data refreshed")
    st.rerun()

df_news = news[
    (news["company"] == company) &
    (news["published_date"].dt.date >= date_range[0]) &
    (news["published_date"].dt.date <= date_range[1])
]

df_fin = fin.loc[fin["company"] == company].reset_index(drop=True)
if df_fin.empty:
    st.error("No financial data for selected company")
    st.stop()

df_fin = df_fin.iloc[0]

news_risk = round(min(100, abs(df_news["sentiment_score"].mean() * 100)), 1) if not df_news.empty else 10
financial_risk = round(min(100, (df_fin.get("pd_pct") or 0) * 15), 1)
overall_risk = round(0.4 * news_risk + 0.6 * financial_risk, 1)

risk_driver = "Financials" if financial_risk > news_risk else "News"

if overall_risk >= alert_threshold:
    alert_msg, alert_color = "🚨 ALERT", "red"
elif overall_risk >= alert_threshold - 15:
    alert_msg, alert_color = "⚠️ MONITOR CLOSELY", "orange"
else:
    alert_msg, alert_color = "✅ NO ALERT", "green"

st.title(f"📊 {company} — Wholesale Credit Risk Overview")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Overall Risk %", overall_risk)
k2.metric("News Risk %", news_risk)
k3.metric("Financial Risk %", financial_risk)
k4.metric("Risk Driver", risk_driver)

st.markdown(f"<h3 style='color:{alert_color}'>{alert_msg}</h3>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs([
    "🏠 Company Dashboard",
    "📊 Financials",
    "🔄 Compare Companies",
    "🏆 Portfolio View"
])

with tab1:
    c1, c2 = st.columns(2)

    with c1:
        st.plotly_chart(
            px.pie(
                names=["News Risk", "Financial Risk"],
                values=[news_risk, financial_risk],
                title="Risk Contribution"
            ),
            use_container_width=True
        )

    with c2:
        st.plotly_chart(
            go.Figure(go.Indicator(
                mode="gauge+number",
                value=overall_risk,
                gauge={"axis": {"range": [0, 100]}}
            )),
            use_container_width=True
        )

    st.subheader("Sentiment Trend")
    st.plotly_chart(
        px.line(df_news, x="published_date", y="sentiment_score"),
        use_container_width=True
    )

    st.subheader("Recent News")
    if not df_news.empty:
        AgGrid(df_news[["published_date", "title", "sentiment_label", "source"]])

with tab2:
    m1, m2, m3 = st.columns(3)
    m1.metric("Revenue ($Bn)", df_fin.get("revenue_usd_bn"))
    m2.metric("Revenue Growth %", df_fin.get("revenue_growth_pct"))
    m3.metric("Credit Rating", df_fin.get("credit_rating"))

    m4, m5, m6 = st.columns(3)
    m4.metric("Debt / Equity", df_fin.get("debt_to_equity"))
    m5.metric("Interest Coverage", df_fin.get("interest_coverage"))
    m6.metric("Probability of Default %", df_fin.get("pd_pct"))

    radar_values = [
        df_fin.get("revenue_growth_pct") or 0,
        df_fin.get("ebitda_margin_pct") or 0,
        df_fin.get("roe_pct") or 0,
        max(0, 100 - (df_fin.get("debt_to_equity") or 0) * 10),
        (df_fin.get("interest_coverage") or 0) * 5
    ]

    radar = go.Figure()
    radar.add_trace(go.Scatterpolar(
        r=radar_values,
        theta=["Growth", "Margin", "ROE", "Leverage", "Coverage"],
        fill="toself"
    ))
    radar.update_layout(title="Financial Health Radar")
    st.plotly_chart(radar, use_container_width=True)

with tab3:
    peers = st.multiselect("Select Peers", companies, default=companies[:3])
    peer_fin = fin[fin["company"].isin(peers)].copy()
    peer_fin["overall_risk"] = peer_fin["pd_pct"] * 15

    st.plotly_chart(px.bar(peer_fin, x="company", y="revenue_usd_bn"), use_container_width=True)
    st.plotly_chart(px.bar(peer_fin, x="company", y="pd_pct"), use_container_width=True)
    st.plotly_chart(px.bar(peer_fin, x="company", y="overall_risk"), use_container_width=True)

with tab4:
    portfolio = fin.copy()
    portfolio["overall_risk"] = portfolio["pd_pct"] * 15
    AgGrid(portfolio.sort_values("overall_risk", ascending=False))
    st.plotly_chart(
        px.imshow(
            portfolio.pivot_table(index="company", values="overall_risk"),
            color_continuous_scale="Reds"
        ),
        use_container_width=True
    )

st.caption(f"Last refreshed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
