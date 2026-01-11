# scraper/financials_scraper.py

import yfinance as yf
import pandas as pd
import os

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

FINANCIALS_PATH = os.path.join(DATA_DIR, "financials.csv")

COMPANIES = {
    "Apple": "AAPL",
    "Microsoft": "MSFT",
    "Tesla": "TSLA",
    "Nvidia": "NVDA",
    "Amazon": "AMZN",
    "JPMorgan": "JPM",
    "Goldman Sachs": "GS",
    "Boeing": "BA",
    "Ford": "F"
}

def derive_credit_rating(de, icr):
    if de < 0.6 and icr > 20:
        return "AAA"
    if de < 0.8 and icr > 15:
        return "AA"
    if de < 1.5 and icr > 8:
        return "A"
    if de < 3.0 and icr > 4:
        return "BBB"
    if de < 6.0:
        return "BB"
    return "B"

def derive_pd(rating):
    return {
        "AAA": 0.2,
        "AA": 0.3,
        "A": 0.6,
        "BBB": 1.5,
        "BB": 4.0,
        "B": 7.5
    }.get(rating, 5.0)

def fetch_financials():
    rows = []

    for company, ticker in COMPANIES.items():
        print(f"Fetching financials for {company}")

        stock = yf.Ticker(ticker)
        info = stock.info or {}

        revenue = info.get("totalRevenue")
        ebitda = info.get("ebitda")
        roe = info.get("returnOnEquity")
        revenue_growth = info.get("revenueGrowth")

        total_debt = info.get("totalDebt")
        equity = info.get("totalStockholderEquity")
        interest_expense = info.get("interestExpense")

        revenue_bn = revenue / 1e9 if revenue else None
        revenue_growth_pct = round(revenue_growth * 100, 2) if revenue_growth else None

        if total_debt and equity and equity != 0:
            debt_to_equity = round(total_debt / equity, 2)
        else:
            debt_to_equity = 3.0

        if ebitda and interest_expense and interest_expense != 0:
            interest_coverage = round(abs(ebitda / interest_expense), 2)
        else:
            interest_coverage = 4.0

        if ebitda and revenue:
            ebitda_margin_pct = round((ebitda / revenue) * 100, 2)
        else:
            ebitda_margin_pct = None

        roe_pct = round(roe * 100, 2) if roe else None

        rating = derive_credit_rating(debt_to_equity, interest_coverage)
        pd_pct = derive_pd(rating)

        rows.append({
            "company": company,
            "revenue_usd_bn": revenue_bn,
            "revenue_growth_pct": revenue_growth_pct,
            "debt_to_equity": debt_to_equity,
            "interest_coverage": interest_coverage,
            "ebitda_margin_pct": ebitda_margin_pct,
            "roe_pct": roe_pct,
            "credit_rating": rating,
            "pd_pct": pd_pct
        })

    df = pd.DataFrame(rows)
    df.to_csv(FINANCIALS_PATH, index=False)
    print(f"\n✅ Financials saved to {FINANCIALS_PATH}")

if __name__ == "__main__":
    fetch_financials()
