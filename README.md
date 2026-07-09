# ChronoCart — Real-time E-commerce Price Tracker

A price-tracking and alerting system: paste a Daraz product link, set a
target price, and ChronoCart checks the price on a schedule and notifies
you when it drops. Built to match the architecture and class diagrams
provided (Web Dashboard → API Controller → Core Price Tracking Pipeline →
Relational + NoSQL data stores → Mail/Push notifications).

> **Note on scope:** the project report PDF's narrative (Chapters 1–4)
> describes a much larger AI-driven marketplace — dynamic pricing,
> demand forecasting, delivery optimization, vendor dashboards. That text
> doesn't match the architecture/class diagrams you provided, which
> describe a focused price-watcher app. This codebase implements **the
> diagrams** (price scraping, watchlists, alerts) since they're the
> concrete, buildable spec. If you need the report text and the code to
> match, the report should be rewritten to describe this system, or this
> system would need much more (pricing AI, vendor/admin roles, delivery
> logic) added to match the report — happy to help with either.

## Architecture

```
User Device → Web Dashboard (HTML/CSS/JS)
                  │  HTTP/REST (JSON)
                  ▼
        Flask API Controller
        ├─ UserAuthentication (JWT)
        ├─ Product Data Aggregator
        ├─ WatchlistProcessor
        └─ NotificationEngine
                  │
      ┌───────────┼────────────────┐
      ▼                            ▼
Core Price Tracking Pipeline   Data Store Layer
├─ ScraperService              ├─ PostgreSQL (Users, Watchlist, Products)
├─ DarazScraper (IPriceScraper)└─ MongoDB (price_logs / price history)
└─ APScheduler ("Wait" service)
      │
      ▼
External Services: SMTP mail + push notification placeholder
```

## Project layout

```
chronocart/
├── backend/
│   ├── app/
│   │   ├── models/        # SQLAlchemy models + Mongo wrapper
│   │   ├── services/      # AuthService, WatchlistService, ScraperService, NotificationService
│   │   ├── scrapers/      # IPriceScraper interface + DarazScraper
│   │   └── routes/        # Flask blueprints (the "API Controller")
│   ├── config.py
│   ├── run.py              # entrypoint + APScheduler background job
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── templates/index.html
    ├── static/css/style.css
    ├── static/js/app.js
    └── serve.py             # simple static server for local dev
```

## Setup

### 1. Prerequisites
- Python 3.10+
- PostgreSQL running locally (or remote)
- MongoDB running locally (or remote)

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env with your real DB credentials / SMTP creds

# create the postgres database first, e.g.:
#   createdb chronocart

python run.py
```

The API runs on `http://localhost:5000`. Health check: `GET /api/health`.

A background scheduler (APScheduler) re-scrapes every tracked product
every `SCRAPE_INTERVAL_SECONDS` (default 1 hour) and fires email/push
alerts when a watched price drops to or below the user's target.

### 3. Frontend

In a second terminal:

```bash
cd frontend
pip install flask
python serve.py
```

Open `http://localhost:8080`.

> The frontend calls `/api/*` as relative paths. For local dev across two
> ports you'll either need a reverse proxy, or simplest: copy
> `frontend/templates` and `frontend/static` into the `backend/` Flask app
> and serve them from there (Flask already supports `template_folder` /
> `static_folder` args) so everything is one origin. The two-server setup
> here is split for clarity of "frontend vs backend" per the diagram.

### 4. Try it

1. Register an account on the dashboard.
2. Paste a Daraz product URL (e.g. `https://www.daraz.com.bd/products/...`)
   and optionally a target price.
3. Trigger a manual scrape so you don't have to wait an hour:
   ```bash
   curl -X POST http://localhost:5000/api/scraper/run \
     -H "Authorization: Bearer <your_jwt_token>"
   ```
4. Refresh the dashboard — the ticker row updates with the live price and
   sparkline; click a row to see full history and the lowest price seen.

## On the Daraz scraper — please read this

`app/scrapers/daraz_scraper.py` is a genuine, working-as-designed scraper,
**not a guaranteed-to-work one**. Daraz (like most e-commerce platforms):

- renders much of its page client-side via JavaScript,
- changes its HTML/CSS class names periodically,
- runs bot detection that can block or rate-limit plain HTTP requests.

The scraper's primary strategy is to extract a `window.pdpData = {...}`
JSON blob that Daraz embeds directly in product page HTML (this is more
stable than scraping rendered markup). If that's not found, it falls back
to HTML heuristics. If Daraz changes its page structure, **`ScraperError`
will be raised** and logged — that's expected, not a bug in this codebase.

If you need this to be more robust for a real deployment:
- Swap to a headless browser (Playwright/Selenium) to handle JS-rendered
  content reliably, at the cost of speed and resource use.
- Add rotating proxies / longer delays between requests to avoid blocks.
- Consider a paid scraping API (Apify, ScraperAPI, etc.) if uptime matters
  more than running your own scraper.

For your course submission, this is worth mentioning honestly in your
Limitations section (you already have a similar limitation listed re:
"Dependence on real-time data accuracy" — this is the concrete technical
reason why).

## API reference (quick)

| Method | Path                                  | Auth | Description |
|--------|----------------------------------------|------|--------------|
| POST   | /api/auth/register                     | No   | Create account |
| POST   | /api/auth/login                        | No   | Get JWT |
| GET    | /api/auth/me                           | Yes  | Current user |
| PUT    | /api/auth/notification-settings        | Yes  | Toggle email/push |
| GET    | /api/products                          | No   | List tracked products |
| GET    | /api/products/:id/history              | No   | Price history for a product |
| GET    | /api/watchlist                         | Yes  | Current user's watchlist |
| POST   | /api/watchlist                         | Yes  | Add product (by URL) to watchlist |
| DELETE | /api/watchlist/:id                     | Yes  | Remove item |
| PUT    | /api/watchlist/:id/target-price        | Yes  | Update alert price |
| GET    | /api/watchlist/alerts                  | Yes  | Items that have hit target |
| POST   | /api/scraper/run                       | Yes  | Trigger full scraping cycle |
| POST   | /api/scraper/run/:product_id           | Yes  | Scrape one product now |

## Mapping to your UML Class Diagram

| Diagram class         | Implementation |
|------------------------|-----------------|
| `APIController`        | Flask blueprints in `app/routes/` |
| `UserAuthentication`   | `app/services/auth_service.py` |
| `WatchlistProcessor`   | `app/services/watchlist_service.py` |
| `RelationalDatabase`   | `app/models/user.py`, `app/models/watchlist.py` (SQLAlchemy/PostgreSQL) |
| `NoSQLDatabase`        | `app/models/price_history.py` (PyMongo/MongoDB) |
| `ScraperService`       | `app/services/scraper_service.py` |
| `IPriceScraper`        | `app/scrapers/base_scraper.py` |
| `DarazScraper`         | `app/scrapers/daraz_scraper.py` |
