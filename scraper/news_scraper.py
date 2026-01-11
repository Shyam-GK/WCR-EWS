# scraper/news_scraper.py
import os
import time
import hashlib
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
RAW_NEWS_PATH = os.path.join(DATA_DIR, "raw_news.csv")


COMPANIES = [
    "Apple", "Microsoft", "Tesla", "Nvidia", "Amazon",
    "Meta", "Google", "JPMorgan", "Goldman Sachs",
    "Boeing", "Intel", "Ford", "Moderna", "Pfizer",
    "Rivian", "Lucid", "Carnival", "AMC Entertainment"
]

SECTOR_MAP = {
    "Apple": "Technology", "Microsoft": "Technology", "Nvidia": "Semiconductors",
    "Tesla": "EV", "Rivian": "EV", "Lucid": "EV",
    "Amazon": "E-Commerce", "Meta": "Technology", "Google": "Technology",
    "JPMorgan": "Banking", "Goldman Sachs": "Banking",
    "Boeing": "Aerospace", "Intel": "Semiconductors", "Ford": "Automobile",
    "Moderna": "Pharma", "Pfizer": "Pharma",
    "Carnival": "Travel", "AMC Entertainment": "Media"
}

HEADERS = {"User-Agent": "Mozilla/5.0"}

def _hash(txt): return hashlib.md5(txt.encode()).hexdigest()

def _clean(txt): return " ".join(txt.split()) if txt else ""

def scrape_yahoo(company, max_articles=10):
    ticker_map = {
        "Apple": "AAPL", "Microsoft": "MSFT", "Tesla": "TSLA",
        "Nvidia": "NVDA", "Amazon": "AMZN", "Meta": "META",
        "Google": "GOOGL", "JPMorgan": "JPM", "Goldman Sachs": "GS",
        "Boeing": "BA", "Intel": "INTC", "Ford": "F",
        "Moderna": "MRNA", "Pfizer": "PFE", "Rivian": "RIVN",
        "Lucid": "LCID", "Carnival": "CCL", "AMC Entertainment": "AMC"
    }

    ticker = ticker_map.get(company)
    if not ticker:
        return []

    url = f"https://finance.yahoo.com/quote/{ticker}/news?p={ticker}"
    r = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(r.text, "html.parser")

    rows = []
    for li in soup.select("li.js-stream-content")[:max_articles]:
        title = _clean(li.get_text())
        link = li.find("a")
        if title and link:
            rows.append({
                "company": company,
                "sector": SECTOR_MAP.get(company, "Unknown"),
                "title": title,
                "sentiment_label": None,
                "sentiment_score": None,
                "source": "Yahoo Finance",
                "url": urljoin("https://finance.yahoo.com", link.get("href")),
                "published_date": datetime.now().strftime("%Y-%m-%d"),
                "fetch_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "coverage_flag": "NEWS",
                "unique_key": _hash(company + title)
            })
    return rows


def scrape_all_news(force_refresh=False):
    print("=== NEWS SCRAPING STARTED ===")

    existing = pd.read_csv(RAW_NEWS_PATH) if os.path.exists(RAW_NEWS_PATH) and not force_refresh else pd.DataFrame()
    collected = []

    for company in COMPANIES:
        print(f"Fetching → {company}")
        rows = scrape_yahoo(company)
        collected.extend(rows)
        time.sleep(1.5)
    for company in COMPANIES:
        if not any(r["company"] == company for r in collected):
            collected.append({
                "company": company,
                "sector": SECTOR_MAP.get(company, "Unknown"),
                "title": "No recent media coverage",
                "sentiment_label": "Neutral",
                "sentiment_score": 0.0,
                "source": "System",
                "url": "",
                "published_date": datetime.now().strftime("%Y-%m-%d"),
                "fetch_date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "coverage_flag": "FALLBACK",
                "unique_key": _hash(company + "fallback")
            })

    new_df = pd.DataFrame(collected)
    final_df = pd.concat([existing, new_df], ignore_index=True) if not existing.empty else new_df
    final_df.drop_duplicates(subset=["unique_key"], inplace=True)

    final_df.to_csv(RAW_NEWS_PATH, index=False)
    print(f"Saved {len(final_df)} rows → {RAW_NEWS_PATH}")
    print("=== SCRAPING FINISHED ===")

if __name__ == "__main__":
    scrape_all_news(force_refresh=True)
