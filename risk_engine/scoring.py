
import pandas as pd

def compute_risk_scores(news_df: pd.DataFrame, fin_df: pd.DataFrame) -> pd.DataFrame:
    news_df = news_df.copy()
    fin_df = fin_df.copy()

    news_df.columns = news_df.columns.str.lower().str.replace(" ", "_")
    fin_df.columns = fin_df.columns.str.lower().str.replace(" ", "_")

    if "published_date" in news_df.columns:
        news_df["published_date"] = pd.to_datetime(
            news_df["published_date"], errors="coerce"
        )

    results = []

    for company in news_df["company"].dropna().unique():
        c_news = news_df[news_df["company"] == company]

        if c_news.empty:
            continue

        avg_sentiment = c_news["sentiment_score"].mean()
        negative_news_pct = (
            (c_news["sentiment_label"] == "Negative").mean() * 100
        )
        news_volume = len(c_news)

        fin_row = fin_df[fin_df["company"] == company]
        if fin_row.empty:
            pd_pct = 3.0
        else:
            pd_pct = fin_row.iloc[0].get("pd_pct", 3.0)

        news_risk = abs(avg_sentiment) * 100
        financial_risk = pd_pct * 15
        overall_risk = round(0.4 * news_risk + 0.6 * financial_risk, 1)

        results.append({
            "company": company,
            "avg_sentiment": round(avg_sentiment, 3),
            "negative_news_perc": round(negative_news_pct, 1),
            "news_volume": news_volume,
            "news_risk_score": round(news_risk, 1),
            "financial_risk_score": round(financial_risk, 1),
            "overall_risk_score": overall_risk
        })

    return pd.DataFrame(results)
