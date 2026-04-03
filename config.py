"""
Configuration settings for the Profit Comparison Dashboard.
"""

# Supported stores for price scraping
SUPPORTED_STORES = [
    "Carrefour",
    "Union Coop",
    "Ad Coop",
    "Sharjah Coop"
]

# Store URLs for scraping
STORE_URLS = {
    "Carrefour": "https://www.carrefouruae.com",
    "Union Coop": "https://www.unioncoop.ae",
    "Ad Coop": "https://www.adcoopmarket.com",
    "Sharjah Coop": "https://www.sharjahcoop.com"
}

# Apify actor IDs for web scraping
APIFY_ACTORS = {
    "web_scraper": "apify/web-scraper",
    "cheerio_scraper": "apify/cheerio-scraper"
}

# Scraping configuration
SCRAPE_CONFIG = {
    "max_retries": 3,
    "delay_between_requests": 2,  # seconds
    "timeout": 30  # seconds
}

# UI Configuration
UI_CONFIG = {
    "page_title": "Profit Comparison Dashboard",
    "page_icon": "📊",
    "layout": "wide"
}

# Color scheme
COLORS = {
    "profit_high": "#28a745",    # Green
    "profit_low": "#dc3545",     # Red
    "neutral": "#6c757d",        # Gray
    "primary": "#007bff",        # Blue
    "background": "#f8f9fa"      # Light gray
}

# Default profit increase target
TARGET_PROFIT_INCREASE = 40  # percentage
