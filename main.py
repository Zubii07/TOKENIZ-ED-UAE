"""
Profit Comparison Dashboard – FastAPI Backend
Handles price scraping (via Apify or fallback mock) and margin calculations.
"""

import os
import asyncio
import random
import logging
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get Apify token from environment
APIFY_TOKEN = os.getenv("APIFY_API_TOKEN", "")

app = FastAPI(
    title="Profit Comparison Dashboard API",
    description="Scrape retail prices & calculate supplier vs distributor profit margins",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Pydantic Models ─────────────────────────────────────────────────────────

class ScrapeRequest(BaseModel):
    query: str          # product name or URL

class ProfitRequest(BaseModel):
    distributor_price: float
    supplier_price: float
    selling_price: float

class PriceRecord(BaseModel):
    store: str
    price: float
    product: str

class ProfitResult(BaseModel):
    distributor_profit: float
    supplier_profit: float
    distributor_margin: float
    supplier_margin: float
    profit_increase: float

# ─── Store Configs ─────────────────────────────────────────────────────────

STORES = [
    {"name": "Carrefour",     "url": "https://www.carrefouruae.com"},
    {"name": "Union Coop",    "url": "https://www.unioncoop.ae"},
    {"name": "Al Adil Coop",  "url": "https://www.aladilgroup.com"},
    {"name": "Sharjah Coop",  "url": "https://www.sharjahcoop.ae"},
]

# ─── Apify Scraper ──────────────────────────────────────────────────────────

async def scrape_with_apify(query: str) -> list[dict]:
    """Use Apify's generic web scraper to fetch prices from retail sites."""
    if not APIFY_TOKEN:
        logger.warning("No APIFY_API_TOKEN found in environment")
        return []
    
    try:
        from apify_client import ApifyClient
        client = ApifyClient(APIFY_TOKEN)

        urls_to_scrape = [
            f"{store['url']}/search?q={query.replace(' ', '+')}"
            for store in STORES
        ]

        run_input = {
            "startUrls": [{"url": u} for u in urls_to_scrape],
            "pageFunction": """
                async function pageFunction(context) {
                    const { $, request } = context;
                    const results = [];
                    const storeMap = {
                        'carrefouruae.com': 'Carrefour',
                        'unioncoop.ae': 'Union Coop',
                        'aladilgroup.com': 'Al Adil Coop',
                        'sharjahcoop.ae': 'Sharjah Coop',
                    };
                    const storeName = Object.entries(storeMap).find(([k]) => request.url.includes(k))?.[1] || 'Unknown';
                    $('[class*="product"], [class*="item"]').slice(0, 3).each((_, el) => {
                        const name = $(el).find('[class*="name"], [class*="title"]').first().text().trim();
                        const rawPrice = $(el).find('[class*="price"]').first().text().trim();
                        const price = parseFloat(rawPrice.replace(/[^0-9.]/g, ''));
                        if (name && !isNaN(price) && price > 0) {
                            results.push({ store: storeName, product: name, price });
                        }
                    });
                    return results;
                }
            """,
            "maxRequestsPerCrawl": 20,
        }

        run = client.actor("apify/web-scraper").call(run_input=run_input)
        items = []
        for item in client.dataset(run["defaultDatasetId"]).iterate_items():
            if isinstance(item, list):
                items.extend(item)
            elif isinstance(item, dict) and "store" in item:
                items.append(item)

        return items if items else []

    except Exception as e:
        logger.warning(f"Apify scraping failed: {e}")
        return []


# ─── Fallback Mock Data ──────────────────────────────────────────────────────

def generate_mock_prices(query: str) -> list[dict]:
    """
    Realistic mock price data for UAE grocery retail.
    Used when Apify token is absent or scraping fails.
    """
    base_price = round(random.uniform(6.5, 18.0), 2)
    noise = lambda: round(random.uniform(-1.5, 2.5), 2)

    product_name = query.title()

    return [
        {"store": "Carrefour",    "price": round(base_price + noise(), 2), "product": product_name},
        {"store": "Union Coop",   "price": round(base_price + noise(), 2), "product": product_name},
        {"store": "Al Adil Coop", "price": round(base_price + noise(), 2), "product": product_name},
        {"store": "Sharjah Coop", "price": round(base_price + noise(), 2), "product": product_name},
    ]


def normalize_product_name(name: str, query: str) -> str:
    """Normalize scraped product names back to the search query if too different."""
    if not name or len(name) < 3:
        return query.title()
    query_words = set(query.lower().split())
    name_words  = set(name.lower().split())
    overlap = query_words & name_words
    if len(overlap) / max(len(query_words), 1) < 0.3:
        return query.title()
    return name[:60] if len(name) > 60 else name


# ─── API Endpoints ───────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/scrape", response_model=list[PriceRecord])
async def scrape_prices(payload: ScrapeRequest):
    """
    Scrape product prices from UAE retail stores.
    Falls back to realistic mock data if Apify is unavailable.
    """
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    # Attempt live scrape with token from environment
    results = []
    if APIFY_TOKEN:
        logger.info(f"Attempting Apify scrape for: {query}")
        await asyncio.sleep(0.5)   # politeness delay
        results = await scrape_with_apify(query)

    # Fallback to mock data
    if not results:
        logger.info("Using mock price data (Apify unavailable or returned empty)")
        results = generate_mock_prices(query)

    # Normalise & validate
    cleaned = []
    for r in results:
        price = r.get("price", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            continue
        cleaned.append(
            PriceRecord(
                store=r.get("store", "Unknown"),
                price=round(float(price), 2),
                product=normalize_product_name(r.get("product", ""), query),
            )
        )

    if not cleaned:
        raise HTTPException(status_code=502, detail="Could not retrieve prices. Try again.")

    return cleaned


@app.post("/calculate", response_model=ProfitResult)
def calculate_profit(payload: ProfitRequest):
    """Calculate distributor vs supplier profit comparison."""
    sp  = payload.selling_price
    dp  = payload.distributor_price
    sup = payload.supplier_price

    if sp <= 0:
        raise HTTPException(status_code=400, detail="Selling price must be > 0.")
    if dp < 0 or sup < 0:
        raise HTTPException(status_code=400, detail="Prices cannot be negative.")
    if dp >= sp:
        raise HTTPException(status_code=400, detail="Distributor price must be less than selling price.")
    if sup >= sp:
        raise HTTPException(status_code=400, detail="Supplier price must be less than selling price.")

    dist_profit  = round(sp - dp,  2)
    supp_profit  = round(sp - sup, 2)
    dist_margin  = round((dist_profit / sp) * 100, 2)
    supp_margin  = round((supp_profit / sp) * 100, 2)

    if dist_profit == 0:
        raise HTTPException(status_code=400, detail="Distributor profit is zero; cannot calculate increase.")

    # Use margin point increase instead of % profit increase
    # This is more intuitive: "Your margin increases by X percentage points"
    margin_point_increase = round(supp_margin - dist_margin, 1)

    return ProfitResult(
        distributor_profit=dist_profit,
        supplier_profit=supp_profit,
        distributor_margin=dist_margin,
        supplier_margin=supp_margin,
        profit_increase=margin_point_increase,  # Now shows margin points, not %
    )