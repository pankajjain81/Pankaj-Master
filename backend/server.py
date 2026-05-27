from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import httpx
from bs4 import BeautifulSoup
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage
import json


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Models
class ScanRequest(BaseModel):
    date: str
    market: Optional[str] = "both"  # bse, nse, or both
    
    @classmethod
    def validate_market(cls, v):
        if v not in ["bse", "nse", "both"]:
            raise ValueError("Market must be 'bse', 'nse', or 'both'")
        return v

class SignalAnalysis(BaseModel):
    peer_beats: bool
    sector_momentum: bool
    analyst_upgrades: bool
    volume_buildup: bool
    order_wins: bool
    fii_dii_flows: bool
    technical_setup: bool
    macro_tailwind: bool

class GapUpCandidate(BaseModel):
    rank: int
    company: str
    symbol: str
    key_catalyst: str
    estimated_gap_up: str
    signals: SignalAnalysis
    sector: str
    market_cap: Optional[str] = None

class ScanResponse(BaseModel):
    scan_date: str
    total_candidates: int
    candidates: List[GapUpCandidate]
    scan_timestamp: str
    data_source: str  # "NSE Live", "BSE Live", "NSE+BSE Live", or "Demo"
    raw_company_count: int  # how many results-announcing companies were fetched live


# Data fetching service
class StockDataService:
    def __init__(self):
        self.bse_api = "https://api.bseindia.com/BseIndiaAPI/api"
        self.nse_base = "https://www.nseindia.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
        }

    async def fetch_nse_results_calendar(self, date_str: str):
        """Fetch companies announcing results on NSE via official event-calendar API.

        date_str is in YYYY-MM-DD; NSE API expects DD-MM-YYYY.
        """
        try:
            # Convert YYYY-MM-DD -> DD-MM-YYYY
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            from_date = dt.strftime("%d-%m-%Y")
            to_date = from_date  # single day

            async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
                # Step 1: Hit homepage to obtain cookies (NSE blocks direct API calls)
                await client.get(
                    f"{self.nse_base}/companies-listing/corporate-filings-event-calendar",
                    headers={
                        **self.headers,
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9",
                    },
                )

                # Step 2: Call the event-calendar JSON endpoint
                api_url = f"{self.nse_base}/api/event-calendar"
                response = await client.get(
                    api_url,
                    params={
                        "index": "equities",
                        "from_date": from_date,
                        "to_date": to_date,
                    },
                    headers={
                        **self.headers,
                        "Referer": f"{self.nse_base}/companies-listing/corporate-filings-event-calendar",
                    },
                )

                if response.status_code != 200:
                    logger.warning(f"NSE returned {response.status_code}")
                    return []

                data = response.json()
                if not isinstance(data, list):
                    return []

                # Filter for Financial Results only
                companies = []
                for item in data:
                    purpose = (item.get("purpose") or "").lower()
                    if "financial results" not in purpose:
                        continue
                    companies.append({
                        "symbol": item.get("symbol", ""),
                        "name": item.get("company", "").replace(" Limited", "").replace(" Ltd", "").strip(),
                        "purpose": item.get("purpose", ""),
                        "description": item.get("bm_desc", ""),
                        "date": item.get("date", ""),
                        "source": "NSE",
                        "sector": "Unknown",  # Will be enriched by AI
                    })

                logger.info(f"NSE returned {len(companies)} companies with results on {date_str}")
                return companies

        except Exception as e:
            logger.error(f"Error fetching NSE data: {e}")
            return []

    async def fetch_bse_corp_actions(self, date_str: str):
        """Fetch BSE corporate actions (dividends, splits) for the date as context."""
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            date_param = dt.strftime("%Y%m%d")

            async with httpx.AsyncClient(timeout=15.0) as client:
                url = f"{self.bse_api}/DefaultData/w"
                response = await client.get(
                    url,
                    params={
                        "Fdate": date_param,
                        "Tdate": date_param,
                        "Purposecode": "",
                        "strType": "R",
                        "strCat": "-1",
                        "strScrip": "",
                    },
                    headers={
                        **self.headers,
                        "Referer": "https://www.bseindia.com/",
                        "Origin": "https://www.bseindia.com",
                    },
                )

                if response.status_code != 200:
                    return []

                data = response.json()
                if not isinstance(data, list):
                    return []

                actions = []
                for item in data:
                    actions.append({
                        "symbol": item.get("short_name", ""),
                        "name": item.get("long_name", "").replace(" Ltd", "").strip(),
                        "purpose": item.get("Purpose", ""),
                        "source": "BSE",
                        "sector": "Unknown",
                    })
                logger.info(f"BSE returned {len(actions)} corporate actions on {date_str}")
                return actions

        except Exception as e:
            logger.error(f"Error fetching BSE corporate actions: {e}")
            return []

    async def get_fallback_companies(self, date_str: str):
        """Return curated demo list if live sources fail."""
        return [
            {"symbol": "CUMMINSIND", "name": "Cummins India", "sector": "Industrial Manufacturing", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "GILLETTE", "name": "Gillette India", "sector": "FMCG", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "PGEL", "name": "PG Electroplast", "sector": "Electronics", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "ELGIEQUIP", "name": "Elgi Equipments", "sector": "Industrial Equipment", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "SWANENERGY", "name": "Swan Defence & Heavy Industries", "sector": "Defence", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "ISGEC", "name": "ISGEC Heavy Engineering", "sector": "Capital Goods", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "TCIEXP", "name": "TCI Express", "sector": "Logistics", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "SUPRIYA", "name": "Supriya Lifescience", "sector": "Pharma", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "GABRIEL", "name": "Gabriel India", "sector": "Auto Components", "purpose": "Financial Results", "source": "Demo"},
            {"symbol": "ASAHIINDIA", "name": "Asahi India Glass", "sector": "Auto Components", "purpose": "Financial Results", "source": "Demo"},
        ]


# AI Analysis Service
class AIAnalysisService:
    def __init__(self):
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
    
    async def analyze_gap_up_potential(self, companies: List[dict], scan_date: str, tense_context: str = "TODAY (results being declared today)") -> List[GapUpCandidate]:
        """Use AI to analyze gap-up potential for companies"""
        try:
            # Create AI chat instance
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"gap_scanner_{datetime.now(timezone.utc).timestamp()}",
                system_message="""You are an expert financial analyst specializing in Indian stock markets (BSE/NSE). 
                Your task is to analyze companies announcing quarterly results and predict their gap-up potential based on multiple signals:
                - Peer beats (same-sector competitors' strong results)
                - Sector momentum (sector index outperformance)
                - Analyst upgrades (recent price target hikes)
                - Volume buildup (accumulation patterns)
                - Order/contract wins (recent announcements)
                - FII/DII flows (institutional buying)
                - Technical setup (MAs, breakouts, relative strength)
                - Macro tailwinds (defence orders, PLI, commodity prices, monsoon)
                
                Provide realistic, conservative estimates based on market conditions."""
            ).with_model("openai", "gpt-5.2")
            
            # Prepare analysis prompt with real NSE/BSE context
            company_lines = []
            for i, c in enumerate(companies[:30]):
                line = f"{i+1}. {c['name']} ({c['symbol']})"
                if c.get('purpose'):
                    line += f" — Purpose: {c['purpose']}"
                if c.get('bse_action'):
                    line += f" | BSE Corp Action: {c['bse_action']}"
                if c.get('description'):
                    desc = c['description'][:200]
                    line += f"\n   Description: {desc}"
                company_lines.append(line)
            companies_str = "\n".join(company_lines)

            prompt = f"""You are analyzing REAL companies that have officially filed board meeting notices with NSE/BSE for {scan_date} to declare their financial results.

⏰ TENSE CONTEXT: {tense_context}

Data Source: NSE Event Calendar (live) + BSE Corporate Actions (live)
Total companies filed: {len(companies)}

For your analysis, SELECT THE TOP 10 candidates from this list that have the highest gap-up potential based on:
- Peer beats: same-sector competitors who reported strong numbers recently
- Sector momentum: sector index outperformance vs Nifty
- Analyst upgrades: recent PT hikes or buy notes
- Volume buildup: accumulation/above-avg volume in last 5 sessions
- Order wins: recent contract/order announcements
- FII/DII flows: institutional buying in stock or sector
- Technical setup: above key MAs, breakout, relative strength
- Macro tailwinds: defence orders, PLI, gold/commodity prices, monsoon, etc.

PRIORITIZE companies that have BOTH "Financial Results" purpose AND a known dividend/special announcement (these tend to gap higher).

Real Companies Filing Results on {scan_date}:
{companies_str}

Return ONLY a valid JSON array (no markdown, no commentary) of exactly 10 entries, ranked best to worst gap-up potential:
[{{
    "rank": 1,
    "company": "Exact Company Name (as given)",
    "symbol": "EXACT_NSE_SYMBOL",
    "key_catalyst": "Specific catalyst: dividend expectation, sector tailwind, peer beat, etc. Be concrete.",
    "estimated_gap_up": "⬆️ 5-8%",
    "signals": {{
        "peer_beats": true,
        "sector_momentum": true,
        "analyst_upgrades": false,
        "volume_buildup": true,
        "order_wins": false,
        "fii_dii_flows": true,
        "technical_setup": true,
        "macro_tailwind": true
    }},
    "sector": "Accurate sector (e.g., Pharma, IT, Auto, Banking)",
    "market_cap": "Large Cap | Mid Cap | Small Cap"
}}]

Use realistic gap-up ranges (1-3%, 2-5%, 3-6%, 4-7%, 5-8%, 6-10%). Vary signal patterns — not every stock should have all 8 signals."""
            
            user_message = UserMessage(text=prompt)

            # Add timeout for AI call
            try:
                response = await asyncio.wait_for(
                    chat.send_message(user_message),
                    timeout=45.0  # 45 second timeout for real-data analysis
                )

                # Parse AI response
                logger.info(f"AI Response received (length: {len(response)})")

                # Extract JSON from response
                candidates = self._parse_ai_response(response)
                if candidates:
                    logger.info(f"Successfully parsed {len(candidates)} candidates from AI")
                    return candidates
                else:
                    logger.warning("No candidates parsed from AI, using fallback")
                    return self._get_fallback_data(companies[:20])
            except asyncio.TimeoutError:
                logger.warning("AI analysis timed out, using fallback data")
                return self._get_fallback_data(companies[:20])
            
        except Exception as e:
            logger.error(f"AI Analysis error: {e}")
            # Return fallback mock data
            return self._get_fallback_data(companies[:20])
    
    def _parse_ai_response(self, response: str) -> List[GapUpCandidate]:
        """Parse AI response and convert to GapUpCandidate objects"""
        try:
            # Try to find JSON in the response
            start_idx = response.find('[')
            end_idx = response.rfind(']') + 1
            
            if start_idx != -1 and end_idx > start_idx:
                json_str = response[start_idx:end_idx]
                data = json.loads(json_str)
                
                candidates = []
                for item in data:
                    candidate = GapUpCandidate(
                        rank=item['rank'],
                        company=item['company'],
                        symbol=item['symbol'],
                        key_catalyst=item['key_catalyst'],
                        estimated_gap_up=item['estimated_gap_up'],
                        signals=SignalAnalysis(**item['signals']),
                        sector=item['sector'],
                        market_cap=item.get('market_cap')
                    )
                    candidates.append(candidate)
                
                return candidates
        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
        
        return []
    
    def _get_fallback_data(self, companies: List[dict]) -> List[GapUpCandidate]:
        """Generate fallback candidates from REAL fetched companies if AI parsing fails.

        Builds neutral analytical entries so the user still sees the real
        companies that filed results, even when the AI step itself fails.
        """
        candidates = []
        for i, c in enumerate(companies[:10]):
            purpose = c.get('purpose', 'Financial Results')
            description = c.get('description', '')
            bse_action = c.get('bse_action', '')

            catalyst_parts = [f"Filed: {purpose}"]
            if bse_action:
                catalyst_parts.append(f"BSE corp action: {bse_action}")
            if description:
                catalyst_parts.append(description[:160])
            catalyst = " — ".join(catalyst_parts) if catalyst_parts else "Board meeting for financial results"

            # Neutral signal estimation: assume dividend-paying = stronger
            has_dividend = "dividend" in purpose.lower() or "dividend" in bse_action.lower()
            estimated = "⬆️ 2-5%" if has_dividend else "⬆️ 1-3%"

            candidates.append(GapUpCandidate(
                rank=i + 1,
                company=c['name'],
                symbol=c['symbol'],
                key_catalyst=catalyst,
                estimated_gap_up=estimated,
                signals=SignalAnalysis(
                    peer_beats=False,
                    sector_momentum=False,
                    analyst_upgrades=False,
                    volume_buildup=False,
                    order_wins=False,
                    fii_dii_flows=False,
                    technical_setup=False,
                    macro_tailwind=has_dividend,
                ),
                sector=c.get('sector', 'Unknown'),
                market_cap=None,
            ))

        return candidates


# Initialize services
data_service = StockDataService()
ai_service = AIAnalysisService()


# API Endpoints
@api_router.get("/")
async def root():
    return {"message": "Gap-Up Scanner API is running"}


@api_router.post("/scanner/scan", response_model=ScanResponse)
async def scan_gap_up_stocks(request: ScanRequest):
    """Main endpoint to scan for gap-up candidates using real-time NSE/BSE data."""
    try:
        logger.info(f"Scanning for date: {request.date}, market: {request.market}")

        # Fetch live data
        nse_companies = []
        bse_actions = []
        if request.market in ["nse", "both"]:
            nse_companies = await data_service.fetch_nse_results_calendar(request.date)
        if request.market in ["bse", "both"]:
            bse_actions = await data_service.fetch_bse_corp_actions(request.date)

        # Merge: enrich NSE result-announcing companies with BSE corp action context
        bse_by_name = {a["name"].upper(): a for a in bse_actions}
        for c in nse_companies:
            key = c["name"].upper()
            if key in bse_by_name:
                c["bse_action"] = bse_by_name[key]["purpose"]

        companies = nse_companies
        raw_count = len(nse_companies)

        # NO companies have filed for this date — return empty (do NOT fall back to demo
        # data, as that would mislead the user into thinking real results exist).
        if not companies:
            data_source = "No filings found"
            scan_doc = {
                "scan_date": request.date,
                "market": request.market,
                "data_source": data_source,
                "raw_company_count": 0,
                "total_candidates": 0,
                "candidates": [],
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            await db.scans.insert_one(scan_doc)
            return ScanResponse(
                scan_date=request.date,
                total_candidates=0,
                candidates=[],
                scan_timestamp=scan_doc["timestamp"],
                data_source=data_source,
                raw_company_count=0,
            )

        # Determine data source label
        data_source = "NSE Live" if not bse_actions else "NSE + BSE Live"

        # Cap input to AI at 30 to keep prompt size reasonable
        ai_input = companies[:30]

        # Pass scan vs today context to AI so it phrases catalysts in correct tense
        scan_dt = datetime.strptime(request.date, "%Y-%m-%d").date()
        today = datetime.now(timezone.utc).date()
        if scan_dt > today:
            tense_context = "UPCOMING (board meetings scheduled in the future — predict gap-up based on signals BEFORE results are declared)"
        elif scan_dt == today:
            tense_context = "TODAY (results being declared today — focus on real-time gap-up potential)"
        else:
            tense_context = "PAST (results already declared — analyze actual outcome and historical gap-up)"

        # AI analysis for gap-up potential
        candidates = await ai_service.analyze_gap_up_potential(ai_input, request.date, tense_context)

        # Limit to top 10 candidates
        candidates = candidates[:10]

        # Store scan in database
        scan_doc = {
            "scan_date": request.date,
            "market": request.market,
            "data_source": data_source,
            "raw_company_count": raw_count,
            "total_candidates": len(candidates),
            "candidates": [c.model_dump() for c in candidates],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        await db.scans.insert_one(scan_doc)

        return ScanResponse(
            scan_date=request.date,
            total_candidates=len(candidates),
            candidates=candidates,
            scan_timestamp=scan_doc["timestamp"],
            data_source=data_source,
            raw_company_count=raw_count,
        )

    except Exception as e:
        logger.error(f"Scan error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/scanner/history")
async def get_scan_history(limit: int = 10):
    """Get recent scan history"""
    try:
        scans = await db.scans.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit).to_list(limit)
        return {"scans": scans}
    except Exception as e:
        logger.error(f"History fetch error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
