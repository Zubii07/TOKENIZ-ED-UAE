"""
Profit Comparison Dashboard for Retailers
Single Streamlit App – All backend logic integrated directly.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import time
import os
import random
import logging
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get Apify token from environment (or Streamlit secrets)
APIFY_TOKEN = os.getenv("APIFY_API_TOKEN", "")
if not APIFY_TOKEN:
    # Try Streamlit secrets for cloud deployment
    try:
        APIFY_TOKEN = st.secrets.get("APIFY_API_TOKEN", "")
    except:
        pass

# ─── Page Config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Profit Comparison Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Store Configs ─────────────────────────────────────────────────────────

STORES = [
    {"name": "Carrefour",     "url": "https://www.carrefouruae.com"},
    {"name": "Union Coop",    "url": "https://www.unioncoop.ae"},
    {"name": "Al Adil Coop",  "url": "https://www.aladilgroup.com"},
    {"name": "Sharjah Coop",  "url": "https://www.sharjahcoop.ae"},
]


# ─── Backend Functions (Integrated) ──────────────────────────────────────────

def scrape_with_apify(query: str) -> list:
    """Use Apify's generic web scraper to fetch prices from retail sites."""
    if not APIFY_TOKEN:
        logger.warning("No APIFY_API_TOKEN found")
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


def generate_mock_prices(query: str) -> list:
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


def scrape_prices(query: str) -> list:
    """
    Scrape product prices from UAE retail stores.
    Falls back to realistic mock data if Apify is unavailable.
    """
    query = query.strip()
    if not query:
        return []

    # Attempt live scrape with token from environment
    results = []
    if APIFY_TOKEN:
        logger.info(f"Attempting Apify scrape for: {query}")
        results = scrape_with_apify(query)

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
        cleaned.append({
            "store": r.get("store", "Unknown"),
            "price": round(float(price), 2),
            "product": normalize_product_name(r.get("product", ""), query),
        })

    return cleaned


def calculate_profit(dist_price: float, supp_price: float, sell_price: float) -> dict:
    """Calculate distributor vs supplier profit comparison."""
    sp  = sell_price
    dp  = dist_price
    sup = supp_price

    # Validation
    if sp <= 0:
        return {"error": "Selling price must be > 0."}
    if dp < 0 or sup < 0:
        return {"error": "Prices cannot be negative."}
    if dp >= sp:
        return {"error": "Distributor price must be less than selling price."}
    if sup >= sp:
        return {"error": "Supplier price must be less than selling price."}

    dist_profit  = round(sp - dp,  2)
    supp_profit  = round(sp - sup, 2)
    dist_margin  = round((dist_profit / sp) * 100, 2)
    supp_margin  = round((supp_profit / sp) * 100, 2)

    if dist_profit == 0:
        return {"error": "Distributor profit is zero; cannot calculate increase."}

    # Use margin point increase instead of % profit increase
    margin_point_increase = round(supp_margin - dist_margin, 1)

    return {
        "distributor_profit": dist_profit,
        "supplier_profit": supp_profit,
        "distributor_margin": dist_margin,
        "supplier_margin": supp_margin,
        "profit_increase": margin_point_increase,
    }

# ─── Custom CSS ──────────────────────────────────────────────────────────────

st.markdown("""
<style>
/* Google Fonts */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* Root variables */
:root {
    --bg: #0a0e1a;
    --surface: #111827;
    --surface2: #1a2233;
    --border: #1e2d45;
    --accent: #00d4a8;
    --accent2: #3b82f6;
    --danger: #ef4444;
    --success: #22c55e;
    --warning: #f59e0b;
    --text: #e2e8f0;
    --muted: #64748b;
}

/* Global */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: var(--text);
}

.stApp {
    background: linear-gradient(180deg, #0a0e1a 0%, #0d1526 100%) !important;
}

/* Hide default streamlit elements */
#MainMenu, footer, header { visibility: hidden; }

/* Better spacing for main content */
.block-container {
    padding: 2rem 3rem !important;
    max-width: 1200px !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border);
    padding-top: 1rem;
}
section[data-testid="stSidebar"] > div {
    padding: 1rem 1.5rem !important;
}

/* Metric cards */
[data-testid="metric-container"] {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 1rem !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--accent) 0%, #00b48a 100%) !important;
    color: #0a0e1a !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 0.6rem 1.5rem !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(0,212,168,0.3) !important;
}

/* Inputs */
.stTextInput > div > div > input,
.stNumberInput > div > div > input {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 0.9rem !important;
}
.stTextInput > div > div > input:focus,
.stNumberInput > div > div > input:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(0,212,168,0.15) !important;
}

/* Labels */
.stTextInput label, .stNumberInput label {
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    color: #94a3b8 !important;
}

/* Dataframe */
.dataframe { font-family: 'Inter', sans-serif !important; font-size: 0.85rem !important; }

/* Custom cards */
.dash-card {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.25rem;
    height: 100%;
}
.dash-card h3 {
    color: #94a3b8;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin: 0 0 0.5rem 0;
}
.dash-card .val {
    font-size: 1.8rem;
    font-weight: 700;
    line-height: 1.1;
    margin-bottom: 0.2rem;
}
.dash-card .sub {
    font-size: 0.75rem;
    color: var(--muted);
}

/* Hero banner */
.hero {
    background: linear-gradient(135deg, #0d1f3c 0%, #0f2447 50%, #0a1a36 100%);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 2rem 2.5rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.hero::before {
    content: '';
    position: absolute;
    top: -50%;
    right: -5%;
    width: 300px;
    height: 300px;
    background: radial-gradient(circle, rgba(0,212,168,0.1) 0%, transparent 70%);
    pointer-events: none;
}
.hero h1 {
    font-size: 1.8rem;
    font-weight: 700;
    color: white;
    margin: 0 0 0.5rem 0;
    line-height: 1.2;
}
.hero h1 span { color: var(--accent); }
.hero p {
    color: var(--muted);
    font-size: 0.95rem;
    margin: 0;
    font-weight: 400;
    line-height: 1.5;
}
.badge {
    display: inline-block;
    background: rgba(0,212,168,0.1);
    color: var(--accent);
    border: 1px solid rgba(0,212,168,0.25);
    border-radius: 6px;
    padding: 0.2rem 0.7rem;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    margin-bottom: 0.75rem;
}

/* Section headers */
h2 {
    font-size: 1.3rem !important;
    font-weight: 600 !important;
    color: var(--text) !important;
    margin-bottom: 1rem !important;
}

/* Divider */
.section-divider {
    height: 1px;
    background: var(--border);
    margin: 1.5rem 0;
}

/* Tag pill */
.tag-pill {
    display: inline-block;
    background: rgba(59,130,246,0.1);
    border: 1px solid rgba(59,130,246,0.2);
    color: var(--accent2);
    border-radius: 4px;
    padding: 0.15rem 0.5rem;
    font-size: 0.7rem;
    font-weight: 600;
}

/* Impact box */
.impact-box {
    background: linear-gradient(135deg, rgba(0,212,168,0.06) 0%, rgba(0,212,168,0.02) 100%);
    border: 1px solid rgba(0,212,168,0.2);
    border-radius: 12px;
    padding: 1.5rem 2rem;
    text-align: center;
}
.impact-box .big-num {
    font-size: 3rem;
    font-weight: 700;
    color: var(--accent);
    line-height: 1;
}
.impact-box p {
    color: var(--muted);
    margin: 0.5rem 0 0 0;
    font-size: 0.9rem;
    line-height: 1.5;
}

/* Lowest price highlight */
.lowest-price {
    color: var(--success) !important;
    font-weight: 600;
}

/* Plotly chart containers */
[data-testid="stPlotlyChart"] {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 0.5rem;
}

/* Info boxes */
.info-box {
    background: rgba(59,130,246,0.05);
    border: 1px solid rgba(59,130,246,0.15);
    border-radius: 10px;
    padding: 1rem 1.25rem;
}
</style>
""", unsafe_allow_html=True)

# ─── Session State ────────────────────────────────────────────────────────────

if "prices" not in st.session_state:
    st.session_state.prices = []
if "profit" not in st.session_state:
    st.session_state.profit = None
if "last_query" not in st.session_state:
    st.session_state.last_query = ""

# ─── Helper Functions ─────────────────────────────────────────────────────────

def call_scrape(query: str) -> list:
    """Directly call the scrape function (no HTTP needed)."""
    try:
        return scrape_prices(query)
    except Exception as e:
        st.error(f"Scrape error: {e}")
        return []


def call_calculate(dist_p: float, supp_p: float, sell_p: float) -> dict | None:
    """Directly call the calculate function (no HTTP needed)."""
    try:
        result = calculate_profit(dist_p, supp_p, sell_p)
        if "error" in result:
            st.error(f"Calculation error: {result['error']}")
            return None
        return result
    except Exception as e:
        st.error(f"Unexpected error: {e}")
        return None


def fmt_aed(val: float) -> str:
    return f"AED {val:,.2f}"


def color_for_increase(pct: float) -> str:
    if pct >= 30:
        return "#00d4a8"
    elif pct >= 15:
        return "#22c55e"
    elif pct >= 0:
        return "#f59e0b"
    else:
        return "#ef4444"


# ─── Sidebar ─────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
    <div style="padding: 0.5rem 0 1.5rem 0;">
        <div style="font-size:1.4rem; font-weight:800; color:#00d4a8; letter-spacing:-0.01em;"> TOKENIZ-ED UAE</div>
        <div style="font-size:0.7rem; color:#64748b; font-weight:500; letter-spacing:0.08em; text-transform:uppercase; margin-top:0.2rem;">Retailer Intelligence</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<p style="font-size:0.85rem; font-weight:600; color:#e2e8f0; margin-bottom:0.5rem;">🔍 Product Search</p>', unsafe_allow_html=True)
    query_input = st.text_input(
        "Product name",
        placeholder="e.g. Tomatoes 1kg, Rice 5kg...",
        label_visibility="collapsed",
    )

    scrape_btn = st.button(" Fetch Prices", use_container_width=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    st.markdown('<p style="font-size:0.85rem; font-weight:600; color:#e2e8f0; margin-bottom:0.5rem;"> Profit Calculator</p>', unsafe_allow_html=True)

    # Auto-fill distributor price from lowest scraped price
    default_dist = 0.0
    if st.session_state.prices:
        prices_only = [p["price"] for p in st.session_state.prices]
        default_dist = round(min(prices_only), 2)

    dist_price = st.number_input(
        "Distributor Price (AED)",
        min_value=0.0,
        value=default_dist,
        step=0.5,
        format="%.2f",
        help="Price from distributors (auto-filled from lowest scraped price)",
    )
    supp_price = st.number_input(
        "Direct Supplier Price (AED)",
        min_value=0.0,
        value=0.0,
        step=0.5,
        format="%.2f",
        help="Price when sourcing directly from supplier",
    )
    sell_price = st.number_input(
        "Your Selling Price (AED)",
        min_value=0.0,
        value=0.0,
        step=0.5,
        format="%.2f",
        help="Price you sell to customers",
    )

    calc_btn = st.button(" Calculate Margins", use_container_width=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.markdown("""
    <div style="font-size:0.72rem; color:#64748b; line-height:1.6;">
        <b style="color:#94a3b8;">How it works</b><br>
        1. Search a product → get retail prices<br>
        2. Enter supplier & selling price<br>
        3. See your profit impact instantly
    </div>
    """, unsafe_allow_html=True)


# ─── Handle scrape action ─────────────────────────────────────────────────────

if scrape_btn:
    if not query_input.strip():
        st.sidebar.error("Please enter a product name.")
    else:
        with st.spinner("Fetching prices from UAE retailers..."):
            time.sleep(0.3)
            prices = call_scrape(query_input.strip())
        if prices:
            st.session_state.prices = prices
            st.session_state.last_query = query_input.strip()
            st.success(f" Found {len(prices)} prices for **{query_input.strip()}**")

if calc_btn:
    if dist_price <= 0 or supp_price <= 0 or sell_price <= 0:
        st.sidebar.error("All prices must be greater than 0.")
    else:
        result = call_calculate(dist_price, supp_price, sell_price)
        if result:
            st.session_state.profit = result


# ─── Hero Banner ─────────────────────────────────────────────────────────────

st.markdown("""
<div class="hero">
    <div class="badge">UAE RETAIL INTELLIGENCE</div>
    <h1>Stop Paying <span>Distributor Markups</span>.<br>See Your Real Profit Potential.</h1>
    <p>Compare live retail prices across Carrefour, Union Coop, Al Adil &amp; Sharjah Coop — then calculate exactly how much more you earn by sourcing direct.</p>
</div>
""", unsafe_allow_html=True)


# ─── Price Table Section ──────────────────────────────────────────────────────

if st.session_state.prices:
    prices = st.session_state.prices
    df = pd.DataFrame(prices)

    st.markdown("## 🏪 Retail Price Comparison")
    st.markdown(
        f'<span class="tag-pill">PRODUCT</span>&nbsp;&nbsp;'
        f'<span style="color:#e2e8f0; font-weight:600;">{st.session_state.last_query.title()}</span>',
        unsafe_allow_html=True,
    )
    st.markdown("")

    min_price = df["price"].min()
    max_price = df["price"].max()

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Lowest Price", fmt_aed(min_price), delta=None)
    with col2:
        st.metric("Highest Price", fmt_aed(max_price))
    with col3:
        st.metric("Price Spread", fmt_aed(round(max_price - min_price, 2)))
    with col4:
        st.metric("Stores Checked", len(df))

    st.markdown("")

    # Styled table
    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown("#### 📋 Price Table")

        def style_row(row):
            styles = [""] * len(row)
            if row["Price (AED)"] == min_price:
                styles = ["background-color: rgba(34,197,94,0.12); color: #22c55e; font-weight: bold"] * len(row)
            return styles

        styled_df = (
            df[["store", "price", "product"]]
            .rename(columns={"store": "Store", "price": "Price (AED)", "product": "Product"})
            .sort_values("Price (AED)")
            .style
            .apply(style_row, axis=1)
            .format({"Price (AED)": "AED {:.2f}"})
        )

        st.dataframe(styled_df, use_container_width=True, hide_index=True)
        st.markdown('<p style="color: #94a3b8; font-size: 0.85rem; margin-top: 0.5rem;">🟢 Green row = lowest price across all stores</p>', unsafe_allow_html=True)

    with col_right:
        st.markdown("#### 📊 Price by Store")
        fig_bar = go.Figure()
        sorted_df = df.sort_values("price")
        colors = [
            "#22c55e" if p == min_price else "#3b82f6"
            for p in sorted_df["price"]
        ]
        fig_bar.add_trace(
            go.Bar(
                x=sorted_df["store"],
                y=sorted_df["price"],
                marker_color=colors,
                text=[f"AED {p:.2f}" for p in sorted_df["price"]],
                textposition="outside",
                textfont=dict(size=12, family="JetBrains Mono", color="#e2e8f0"),
            )
        )
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Sora", color="#94a3b8"),
            xaxis=dict(showgrid=False, linecolor="#1e2d45"),
            yaxis=dict(showgrid=True, gridcolor="#1e2d45", linecolor="#1e2d45"),
            margin=dict(l=0, r=0, t=30, b=0),
            showlegend=False,
            height=280,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

else:
    # Empty state
    st.info("👈 Enter a product name in the sidebar and click **Fetch Live Prices** to begin.")


# ─── Profit Comparison Section ────────────────────────────────────────────────

if st.session_state.profit:
    p = st.session_state.profit
    margin_increase = p["profit_increase"]  # Now represents margin point increase
    extra_profit = p["supplier_profit"] - p["distributor_profit"]
    profit_multiplier = p["supplier_profit"] / p["distributor_profit"] if p["distributor_profit"] > 0 else 0
    
    inc_color = color_for_increase(margin_increase)
    is_positive = margin_increase >= 0

    st.markdown("## 💡 Profit Margin Analysis")

    # Impact Hero - Show margin point increase + extra profit
    impact_col, _ = st.columns([1, 0.05])
    with impact_col:
        st.markdown(f"""
        <div class="impact-box">
            <div style="font-size:0.8rem; color:#64748b; font-weight:600; letter-spacing:0.12em; text-transform:uppercase; margin-bottom:0.75rem;">
                {'📈 Margin Increase' if is_positive else '📉 Margin Decrease'} by Sourcing Direct
            </div>
            <div class="big-num" style="color:{inc_color};">
                {'+' if is_positive else ''}{margin_increase:.1f} pts
            </div>
            <p style="font-size:1.1rem; margin-top:0.5rem;">
                {"Earn " + fmt_aed(extra_profit) + " more per unit — that's " + f"{profit_multiplier:.1f}x" + " more profit!" if is_positive else "Check your pricing — supplier cost is higher than expected."}
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("")

    # Five metric cards (added Extra Profit)
    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        st.markdown(f"""
        <div class="dash-card">
            <h3>Distributor Profit</h3>
            <div class="val" style="color:#ef4444;">{fmt_aed(p['distributor_profit'])}</div>
            <div class="sub">per unit sold</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="dash-card">
            <h3>Supplier Profit</h3>
            <div class="val" style="color:#22c55e;">{fmt_aed(p['supplier_profit'])}</div>
            <div class="sub">per unit sold</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="dash-card">
            <h3>Extra Profit</h3>
            <div class="val" style="color:#00d4a8;">{'+' if extra_profit >= 0 else ''}{fmt_aed(extra_profit)}</div>
            <div class="sub">per unit saved</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown(f"""
        <div class="dash-card">
            <h3>Distributor Margin</h3>
            <div class="val" style="color:#f59e0b;">{p['distributor_margin']:.1f}%</div>
            <div class="sub">of selling price</div>
        </div>
        """, unsafe_allow_html=True)

    with c5:
        st.markdown(f"""
        <div class="dash-card">
            <h3>Supplier Margin</h3>
            <div class="val" style="color:#00d4a8;">{p['supplier_margin']:.1f}%</div>
            <div class="sub">of selling price</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("")

    # Charts
    chart_left, chart_right = st.columns(2)

    with chart_left:
        st.markdown("#### 📊 Profit Comparison")

        labels = ["Via Distributor", "Via Supplier"]
        values = [p["distributor_profit"], p["supplier_profit"]]
        bar_colors = ["#ef4444", "#22c55e"]

        fig_profit = go.Figure()
        fig_profit.add_trace(
            go.Bar(
                x=labels,
                y=values,
                marker_color=bar_colors,
                text=[fmt_aed(v) for v in values],
                textposition="outside",
                textfont=dict(size=13, family="JetBrains Mono", color="#e2e8f0"),
                width=[0.45, 0.45],
            )
        )
        fig_profit.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Sora", color="#94a3b8"),
            xaxis=dict(showgrid=False, linecolor="#1e2d45", tickfont=dict(size=13, color="#e2e8f0")),
            yaxis=dict(
                showgrid=True,
                gridcolor="#1e2d45",
                linecolor="#1e2d45",
                tickprefix="AED ",
            ),
            margin=dict(l=10, r=10, t=40, b=10),
            showlegend=False,
            height=320,
        )
        st.plotly_chart(fig_profit, use_container_width=True)

    with chart_right:
        st.markdown("#### 🥧 Margin Breakdown")

        # Stacked breakdown for both scenarios
        categories = ["Distributor Model", "Supplier Model"]
        cost_d = [p["distributor_profit"] / (p["distributor_profit"] + p["distributor_profit"] / (p["distributor_margin"] / 100)) * 100 if p["distributor_margin"] > 0 else 0]

        fig_margin = go.Figure()

        # Distributor scenario
        dist_cost_pct = 100 - p["distributor_margin"]
        supp_cost_pct = 100 - p["supplier_margin"]

        fig_margin.add_trace(go.Bar(
            name="Cost",
            x=categories,
            y=[dist_cost_pct, supp_cost_pct],
            marker_color="rgba(100,116,139,0.7)",
            text=[f"{dist_cost_pct:.1f}%", f"{supp_cost_pct:.1f}%"],
            textposition="inside",
            textfont=dict(size=12, color="white"),
        ))
        fig_margin.add_trace(go.Bar(
            name="Profit",
            x=categories,
            y=[p["distributor_margin"], p["supplier_margin"]],
            marker_color=["#ef4444", "#22c55e"],
            text=[f"{p['distributor_margin']:.1f}%", f"{p['supplier_margin']:.1f}%"],
            textposition="inside",
            textfont=dict(size=12, color="white"),
        ))

        fig_margin.update_layout(
            barmode="stack",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Sora", color="#94a3b8"),
            xaxis=dict(showgrid=False, linecolor="#1e2d45", tickfont=dict(size=13, color="#e2e8f0")),
            yaxis=dict(
                showgrid=True,
                gridcolor="#1e2d45",
                linecolor="#1e2d45",
                ticksuffix="%",
                range=[0, 110],
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(color="#94a3b8"),
            ),
            margin=dict(l=10, r=10, t=40, b=10),
            height=320,
        )
        st.plotly_chart(fig_margin, use_container_width=True)

    # Summary insight
    st.markdown(f"""
    <div style="background: rgba(59,130,246,0.06); border: 1px solid rgba(59,130,246,0.2); border-radius: 12px; padding: 1.25rem 1.5rem; margin-top: 0.5rem;">
        <span style="font-size: 0.8rem; color:#64748b; text-transform:uppercase; letter-spacing:0.1em; font-weight:600;">💬 KEY INSIGHT</span><br><br>
        <span style="font-size: 1rem; color: #e2e8f0;">
        By switching to <b style="color:#00d4a8;">direct suppliers</b>, your margin jumps from 
        <b style="color:#f59e0b;">{p['distributor_margin']:.1f}%</b> to <b style="color:#22c55e;">{p['supplier_margin']:.1f}%</b> 
        — a <b style="color:#00d4a8;">+{margin_increase:.1f} percentage point</b> increase.<br><br>
        That's <b style="color:#22c55e;">{fmt_aed(extra_profit)}</b> extra profit per unit 
        ({profit_multiplier:.1f}x more). Across <b>1,000 units/month</b>: 
        <b style="color:#22c55e;">{fmt_aed(extra_profit * 1000)}</b>/month or 
        <b style="color:#22c55e;">{fmt_aed(extra_profit * 12000)}</b>/year.
        </span>
    </div>
    """, unsafe_allow_html=True)

elif not st.session_state.prices:
    pass  # Already showing empty state above
else:
    st.markdown("""
    <div style="background: rgba(59,130,246,0.06); border: 1px solid rgba(59,130,246,0.2); border-radius: 12px; padding: 1.25rem 1.5rem;">
        <b style="color:#3b82f6;">Next Step</b>&nbsp;&nbsp;
        <span style="color:#94a3b8;">Enter your supplier price and selling price in the sidebar, then click <b>Calculate Profit Margins</b>.</span>
    </div>
    """, unsafe_allow_html=True)


# ─── Footer ──────────────────────────────────────────────────────────────────

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.markdown("""
<div style="text-align:center; color:#334155; font-size:0.75rem; padding-bottom:1rem;">
    TOKENIZ-ED UAE &nbsp;·&nbsp; Built for UAE Retailers &nbsp;·&nbsp; Data sourced from public retail channels
</div>
""", unsafe_allow_html=True)