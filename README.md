# 📊 TOKENIZ-ED UAE - Profit Comparison Dashboard for Retailers

A web-based application that demonstrates how sourcing products directly from suppliers instead of distributors can increase profit margins by **40-45%**.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

---

## 🎯 Purpose

This dashboard helps UAE retailers visualize the profit impact of switching from distributors to direct suppliers by:

1. **Comparing retail prices** across major UAE stores (Carrefour, Union Coop, Al Adil Coop, Sharjah Coop)
2. **Calculating profit margins** for both distributor and direct supplier models
3. **Visualizing the difference** with interactive charts and clear metrics

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    STREAMLIT FRONTEND                        │
│                      (app.py - Port 8501)                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ Product     │  │ Profit      │  │ Visualizations      │  │
│  │ Search      │  │ Calculator  │  │ (Charts & Tables)   │  │
│  └──────┬──────┘  └──────┬──────┘  └─────────────────────┘  │
└─────────┼────────────────┼──────────────────────────────────┘
          │                │
          ▼                ▼
┌─────────────────────────────────────────────────────────────┐
│                    FASTAPI BACKEND                           │
│                     (main.py - Port 8000)                   │
│  ┌─────────────────┐    ┌─────────────────────────────────┐ │
│  │ /scrape         │    │ /calculate                      │ │
│  │ - Apify scraper │    │ - Profit calculations           │ │
│  │ - Mock fallback │    │ - Margin analysis               │ │
│  └────────┬────────┘    └─────────────────────────────────┘ │
└───────────┼─────────────────────────────────────────────────┘
            │
            ▼
┌─────────────────────────────────────────────────────────────┐
│                    EXTERNAL SERVICES                         │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ Apify Web Scraper (optional)                        │    │
│  │ - Scrapes UAE retail websites                       │    │
│  │ - Falls back to realistic mock data if unavailable  │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
d:\Margin\
├── app.py              # Streamlit frontend (UI)
├── main.py             # FastAPI backend (API)
├── config.py           # Configuration constants
├── requirements.txt    # Python dependencies
├── .env                # Environment variables (API keys)
├── README.md           # This file
└── venv/               # Python virtual environment
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)

### 1. Clone & Setup

```bash
# Navigate to project directory
cd d:\Margin

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
# Apify API Token (optional - for live scraping)
# Get yours at: https://console.apify.com/account/integrations
APIFY_API_TOKEN=your_apify_api_token_here

# Debug mode
DEBUG=false
```

> **Note:** Without an Apify token, the app uses realistic mock data for demonstration.

### 3. Run the Application

You need **two terminal windows**:

**Terminal 1 - Start Backend (FastAPI):**
```bash
cd d:\Margin
.\venv\Scripts\activate
uvicorn main:app --reload --port 8000
```

**Terminal 2 - Start Frontend (Streamlit):**
```bash
cd d:\Margin
.\venv\Scripts\activate
streamlit run app.py
```

### 4. Access the Dashboard

Open your browser and go to: **http://localhost:8501**

---

## 📖 How to Use

### Step 1: Search for a Product
1. Enter a product name in the sidebar (e.g., "Tomatoes 1kg", "Rice 5kg", "Milk 1L")
2. Click **"🚀 Fetch Prices"**
3. View prices from 4 UAE retail stores

### Step 2: Enter Pricing Data
- **Distributor Price**: Auto-filled with the lowest scraped price (editable)
- **Direct Supplier Price**: Enter what you'd pay sourcing directly
- **Selling Price**: Your retail selling price to customers

### Step 3: Calculate & Analyze
1. Click **"📈 Calculate Margins"**
2. View the profit comparison:
   - Margin point increase (e.g., "+32.9 pts")
   - Extra profit per unit
   - Profit multiplier (e.g., "8.2x more profit")
3. Analyze charts showing profit comparison and margin breakdown

---

## 🔌 API Endpoints

### Backend runs on `http://localhost:8000`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/scrape` | POST | Scrape product prices from UAE stores |
| `/calculate` | POST | Calculate profit margins |
| `/docs` | GET | Interactive API documentation (Swagger UI) |

### Example API Calls

**Scrape Prices:**
```bash
curl -X POST "http://localhost:8000/scrape" \
  -H "Content-Type: application/json" \
  -d '{"query": "tomatoes 1kg"}'
```

**Calculate Margins:**
```bash
curl -X POST "http://localhost:8000/calculate" \
  -H "Content-Type: application/json" \
  -d '{
    "distributor_price": 15.27,
    "supplier_price": 10.00,
    "selling_price": 16.00
  }'
```

---

## 📊 Profit Calculation Logic

### Formulas Used

```
Distributor Profit = Selling Price - Distributor Price
Supplier Profit    = Selling Price - Supplier Price

Distributor Margin % = (Distributor Profit / Selling Price) × 100
Supplier Margin %    = (Supplier Profit / Selling Price) × 100

Margin Point Increase = Supplier Margin % - Distributor Margin %
```

### Example Calculation

| Input | Value |
|-------|-------|
| Distributor Price | AED 15.27 |
| Supplier Price | AED 10.00 |
| Selling Price | AED 16.00 |

| Output | Value |
|--------|-------|
| Distributor Profit | AED 0.73 |
| Supplier Profit | AED 6.00 |
| Distributor Margin | 4.6% |
| Supplier Margin | 37.5% |
| **Margin Increase** | **+32.9 pts** |
| **Extra Profit/Unit** | **AED 5.27** |

---

## 🏪 Supported UAE Stores

| Store | Website |
|-------|---------|
| Carrefour UAE | carrefouruae.com |
| Union Coop | unioncoop.ae |
| Al Adil Coop | aladilgroup.com |
| Sharjah Coop | sharjahcoop.ae |

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| **Frontend** | Streamlit 1.28+ |
| **Backend** | FastAPI 0.115 |
| **Charts** | Plotly 5.17+ |
| **Data** | Pandas 2.0+ |
| **Scraping** | Apify Client |
| **Server** | Uvicorn |
| **Styling** | Custom CSS (Inter font) |

---

## 📦 Dependencies

```
streamlit>=1.28.0      # Web UI framework
pandas>=2.0.0          # Data manipulation
plotly>=5.17.0         # Interactive charts
requests>=2.31.0       # HTTP client
python-dotenv>=1.0.0   # Environment variables
numpy>=1.24.0          # Numerical operations
fastapi==0.115.0       # Backend API framework
uvicorn==0.30.6        # ASGI server
httpx==0.27.2          # Async HTTP client
apify-client==1.8.1    # Web scraping service
```

---

## ⚙️ Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `APIFY_API_TOKEN` | No | Apify API token for live scraping |
| `DEBUG` | No | Enable debug logging (true/false) |

### Backend Configuration

Edit `main.py` to modify:
- Store URLs and configurations
- Mock data generation ranges
- API rate limits

---

## 🎨 UI Features

- **Dark theme** with teal accent colors
- **Responsive layout** that works on all screen sizes
- **Interactive charts** with hover details
- **Real-time calculations** as you adjust inputs
- **Visual highlights** for lowest prices (green)
- **Clean typography** using Inter font family

---

## 🐛 Troubleshooting

### "Cannot connect to backend"
- Ensure FastAPI server is running on port 8000
- Check if another process is using port 8000

### "No prices found"
- Verify your Apify token is valid (if using live scraping)
- The app will fall back to mock data automatically

### Charts not displaying
- Ensure Plotly is installed: `pip install plotly`
- Try refreshing the browser

### Port already in use
```bash
# Find and kill process on port 8000 (Windows)
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Or use a different port
uvicorn main:app --reload --port 8001
```

---

## 📈 Key Insights

This dashboard demonstrates that:

> **Switching from distributors (25-30% margin) to direct suppliers (40-45% margin) can increase your profit by 40-80% per unit.**

For a retailer selling 1,000 units/month with an average AED 5 extra profit per unit:
- **Monthly gain**: AED 5,000
- **Annual gain**: AED 60,000

---

## 🔒 Security Notes

- Never commit your `.env` file with real API keys
- The `.env` file should be in `.gitignore`
- API keys are loaded server-side only

---

## 📝 License

MIT License - feel free to use and modify for your needs.

---

## 👨‍💻 Development

### Running in Development Mode

```bash
# Backend with auto-reload
uvicorn main:app --reload --port 8000

# Frontend with auto-reload (default)
streamlit run app.py
```

### API Documentation

Visit `http://localhost:8000/docs` for interactive Swagger UI documentation.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

**Built for UAE Retailers** 🇦🇪
