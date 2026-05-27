# Gap-Up Scanner - Product Requirements Document

## Original Problem Statement
Create a React-based Gap-Up Scanner that takes input from BSE and NSE websites for stocks whose results are on a selected date, and shows top 10 results with a search button that fetches data in real-time. Display top 20 Gap Up Candidates with company name, key catalyst, and estimated gap-up percentage.

## User Choices
- **Data Source**: BSE/NSE APIs + Web scraping + Third-party APIs
- **Analysis Logic**: AI-powered using GPT-5.2
- **Design**: Professional financial dashboard, modern trading app interface (dark Swiss/high-contrast theme)
- **Updates**: Manual refresh via search button
- **Multi-Signal Analysis**: Peer beats, Sector momentum, Analyst upgrades, Volume buildup, Order/contract wins, FII/DII flows, Technical setup, Macro tailwinds

## Architecture
- **Backend**: FastAPI + MongoDB + emergentintegrations (GPT-5.2)
- **Frontend**: React + Shadcn UI + Tailwind CSS + lucide-react icons
- **Design**: Dark theme (#0A0A0A), JetBrains Mono for numbers, Cabinet Grotesk for headings, IBM Plex Sans for body

## Implemented Features (Phase 1 - Feb 2026)
- [x] Date picker with future date validation
- [x] SCAN MARKETS button with loading state
- [x] AI-powered analysis using GPT-5.2 with 20s timeout + fallback
- [x] Top 10 gap-up candidates table
- [x] Summary cards (Top Gap-Up Estimate, Avg Signals, Top Sector)
- [x] Row expansion with full catalyst + 8-signal breakdown
- [x] Sortable columns (rank, company, gap-up %, sector)
- [x] Signal badges (green checkmark/red X) for all 8 signals
- [x] Disclaimer section
- [x] Toast notifications (sonner)
- [x] Professional dark theme (Swiss high-contrast)
- [x] BSE/NSE data fetching service (with fallback to demo data)
- [x] Scan history stored in MongoDB

## API Endpoints
- `POST /api/scanner/scan` - Main scan endpoint (date, market)
- `GET /api/scanner/history` - Recent scan history
- `GET /api/` - Health check

## Prioritized Backlog
### P0 (Critical for Production)
- Real BSE/NSE scraping parsers (currently stub - falls back to demo companies)
- Add MongoDB index/TTL on scans collection
- Sector filter dropdown in UI

### P1 (Important Enhancements)
- Historical performance tracking of past predictions
- Email alerts for high-confidence gap-up candidates
- Detailed company profile page on click
- Watchlist/favorites functionality
- Export to CSV/Excel

### P2 (Nice-to-Have)
- Real-time WebSocket price updates during market hours
- Pre-market and after-hours scan modes
- Chart integration (TradingView/recharts)
- Portfolio simulator
- Subscription/premium tier with extended analysis

## Test Credentials
N/A - No authentication required

## Tech Stack Details
- Backend deps: fastapi, motor, emergentintegrations, beautifulsoup4, httpx, lxml
- Frontend deps: react 19, react-router-dom, axios, date-fns, sonner, lucide-react, shadcn/ui
