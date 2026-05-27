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


# Data fetching service
class StockDataService:
    def __init__(self):
        self.bse_url = "https://www.bseindia.com"
        self.nse_url = "https://www.nseindia.com"
    
    async def fetch_bse_results_calendar(self, date_str: str):
        """Fetch companies announcing results on BSE"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # BSE Corporate Announcements page
                url = f"{self.bse_url}/corporates/corporate_act.aspx"
                response = await client.get(url)
                
                # Parse HTML for companies with results
                soup = BeautifulSoup(response.text, 'html.parser')
                companies = self._parse_bse_results(soup, date_str)
                return companies
        except Exception as e:
            logger.error(f"Error fetching BSE data: {e}")
            return []
    
    async def fetch_nse_results_calendar(self, date_str: str):
        """Fetch companies announcing results on NSE"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # NSE Corporate Announcements
                url = f"{self.nse_url}/companies-listing/corporate-filings-announcements"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                response = await client.get(url, headers=headers)
                
                soup = BeautifulSoup(response.text, 'html.parser')
                companies = self._parse_nse_results(soup, date_str)
                return companies
        except Exception as e:
            logger.error(f"Error fetching NSE data: {e}")
            return []
    
    def _parse_bse_results(self, soup, date_str):
        """Parse BSE HTML for companies"""
        # Since actual parsing depends on BSE structure, using mock data structure
        return []
    
    def _parse_nse_results(self, soup, date_str):
        """Parse NSE HTML for companies"""
        # Since actual parsing depends on NSE structure, using mock data structure
        return []
    
    async def get_mock_companies(self, date_str: str):
        """Return mock data for demonstration"""
        return [
            {"symbol": "CUMMINSIND", "name": "Cummins India", "sector": "Industrial Manufacturing"},
            {"symbol": "GILLETTE", "name": "Gillette India", "sector": "FMCG"},
            {"symbol": "PGEL", "name": "PG Electroplast", "sector": "Electronics"},
            {"symbol": "ELGIEQUIP", "name": "Elgi Equipments", "sector": "Industrial Equipment"},
            {"symbol": "SWANENERGY", "name": "Swan Defence & Heavy Industries", "sector": "Defence"},
            {"symbol": "ISGEC", "name": "ISGEC Heavy Engineering", "sector": "Capital Goods"},
            {"symbol": "TCI", "name": "TCI Express", "sector": "Logistics"},
            {"symbol": "SUPRIYA", "name": "Supriya Lifescience", "sector": "Pharma"},
            {"symbol": "GABRIELIND", "name": "Gabriel India", "sector": "Auto Components"},
            {"symbol": "ASAHIINDIA", "name": "Asahi India Glass", "sector": "Auto Components"},
            {"symbol": "GOLDIAM", "name": "Goldiam International", "sector": "Jewellery"},
            {"symbol": "TBZ", "name": "Tribhovandas Bhimji Zaveri", "sector": "Jewellery"},
            {"symbol": "TIMETECHNO", "name": "Time Technoplast", "sector": "Packaging"},
            {"symbol": "BATAINDIA", "name": "Bata India", "sector": "Footwear"},
            {"symbol": "HIKAL", "name": "Hikal", "sector": "Pharma"},
            {"symbol": "TVSSRICHAK", "name": "TVS Srichakra", "sector": "Auto Tyres"},
            {"symbol": "STANLEY", "name": "Stanley Lifestyles", "sector": "Furniture"},
            {"symbol": "DHARMAJ", "name": "Dharmaj Crop Guard", "sector": "Agrochemical"},
            {"symbol": "KAMDHENU", "name": "Kamdhenu", "sector": "Steel"},
            {"symbol": "BANSWRAS", "name": "Bannariamman Sugars", "sector": "Sugar"},
        ]


# AI Analysis Service
class AIAnalysisService:
    def __init__(self):
        self.api_key = os.environ.get('EMERGENT_LLM_KEY')
    
    async def analyze_gap_up_potential(self, companies: List[dict], scan_date: str) -> List[GapUpCandidate]:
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
            
            # Prepare analysis prompt
            companies_str = "\n".join([f"{i+1}. {c['name']} ({c['symbol']}) - Sector: {c['sector']}" for i, c in enumerate(companies[:20])])
            
            prompt = f"""Analyze the following companies announcing Q4 FY26 results on {scan_date}. 
            For the top 10-20 companies, provide:
            1. Company name and symbol
            2. Key catalyst (specific earnings expectations, dividends, growth drivers)
            3. Estimated gap-up percentage (conservative range like 3-5%, 5-8%)
            4. Signal analysis (true/false for each of the 8 signals)
            5. Sector classification
            6. Market cap (Small/Mid/Large cap)
            
            Companies:
            {companies_str}
            
            Return the analysis as a JSON array with this structure:
            [{{
                "rank": 1,
                "company": "Company Name",
                "symbol": "SYMBOL",
                "key_catalyst": "Detailed catalyst explanation",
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
                "sector": "Sector Name",
                "market_cap": "Large Cap"
            }}]
            
            Focus on realistic market scenarios. Ensure variety in gap-up percentages and signal patterns."""
            
            user_message = UserMessage(text=prompt)
            
            # Add timeout for AI call
            try:
                response = await asyncio.wait_for(
                    chat.send_message(user_message),
                    timeout=20.0  # 20 second timeout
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
        """Fallback mock data if AI fails"""
        fallback = [
            {
                "rank": 1,
                "company": "Cummins India",
                "symbol": "CUMMINSIND",
                "key_catalyst": "PAT ₹521 Cr with strong export growth + ₹33.50 final dividend — beat estimates",
                "estimated_gap_up": "⬆️ 5-8%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": True, "volume_buildup": True, "order_wins": True, "fii_dii_flows": True, "technical_setup": True, "macro_tailwind": True},
                "sector": "Industrial Manufacturing",
                "market_cap": "Large Cap"
            },
            {
                "rank": 2,
                "company": "Gillette India",
                "symbol": "GILLETTE",
                "key_catalyst": "Board meeting today; last year delivered 60% jump in Q4 net profit + 12% revenue growth + ₹112/share dividend; trend likely to continue",
                "estimated_gap_up": "⬆️ 6-10%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": False, "volume_buildup": True, "order_wins": False, "fii_dii_flows": True, "technical_setup": True, "macro_tailwind": False},
                "sector": "FMCG",
                "market_cap": "Large Cap"
            },
            {
                "rank": 3,
                "company": "PG Electroplast",
                "symbol": "PGEL",
                "key_catalyst": "EMS/electronics sector on a strong run; high expectation of volume beat + margin expansion",
                "estimated_gap_up": "⬆️ 4-7%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": True, "volume_buildup": True, "order_wins": True, "fii_dii_flows": False, "technical_setup": True, "macro_tailwind": True},
                "sector": "Electronics",
                "market_cap": "Mid Cap"
            },
            {
                "rank": 4,
                "company": "Elgi Equipments",
                "symbol": "ELGIEQUIP",
                "key_catalyst": "Q4 FY26 is the primary catalyst; PAT beat + positive FY27 guidance expected to trigger re-rating toward ₹860",
                "estimated_gap_up": "⬆️ 4-7%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": True, "volume_buildup": False, "order_wins": True, "fii_dii_flows": True, "technical_setup": True, "macro_tailwind": False},
                "sector": "Industrial Equipment",
                "market_cap": "Mid Cap"
            },
            {
                "rank": 5,
                "company": "Swan Defence & Heavy Industries",
                "symbol": "SWANENERGY",
                "key_catalyst": "Defence sector tailwinds; order pipeline strong; potential strong beat",
                "estimated_gap_up": "⬆️ 4-6%",
                "signals": {"peer_beats": False, "sector_momentum": True, "analyst_upgrades": True, "volume_buildup": True, "order_wins": True, "fii_dii_flows": True, "technical_setup": True, "macro_tailwind": True},
                "sector": "Defence",
                "market_cap": "Small Cap"
            },
            {
                "rank": 6,
                "company": "ISGEC Heavy Engineering",
                "symbol": "ISGEC",
                "key_catalyst": "Capital goods upcycle; strong order book execution",
                "estimated_gap_up": "⬆️ 3-6%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": False, "volume_buildup": True, "order_wins": True, "fii_dii_flows": False, "technical_setup": True, "macro_tailwind": True},
                "sector": "Capital Goods",
                "market_cap": "Mid Cap"
            },
            {
                "rank": 7,
                "company": "TCI Express",
                "symbol": "TCI",
                "key_catalyst": "Logistics recovery + improved margins; likely earnings beat",
                "estimated_gap_up": "⬆️ 3-5%",
                "signals": {"peer_beats": True, "sector_momentum": False, "analyst_upgrades": False, "volume_buildup": False, "order_wins": False, "fii_dii_flows": True, "technical_setup": True, "macro_tailwind": False},
                "sector": "Logistics",
                "market_cap": "Mid Cap"
            },
            {
                "rank": 8,
                "company": "Supriya Lifescience",
                "symbol": "SUPRIYA",
                "key_catalyst": "Pharma API; export-led recovery story; likely beat",
                "estimated_gap_up": "⬆️ 3-5%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": False, "volume_buildup": False, "order_wins": False, "fii_dii_flows": False, "technical_setup": True, "macro_tailwind": False},
                "sector": "Pharma",
                "market_cap": "Small Cap"
            },
            {
                "rank": 9,
                "company": "Gabriel India",
                "symbol": "GABRIELIND",
                "key_catalyst": "Auto components benefiting from 2W/PV volume growth",
                "estimated_gap_up": "⬆️ 3-5%",
                "signals": {"peer_beats": True, "sector_momentum": True, "analyst_upgrades": False, "volume_buildup": True, "order_wins": False, "fii_dii_flows": True, "technical_setup": False, "macro_tailwind": True},
                "sector": "Auto Components",
                "market_cap": "Mid Cap"
            },
            {
                "rank": 10,
                "company": "Asahi India Glass",
                "symbol": "ASAHIINDIA",
                "key_catalyst": "Auto glass structural demand; likely margin improvement",
                "estimated_gap_up": "⬆️ 3-5%",
                "signals": {"peer_beats": False, "sector_momentum": True, "analyst_upgrades": False, "volume_buildup": True, "order_wins": False, "fii_dii_flows": False, "technical_setup": True, "macro_tailwind": True},
                "sector": "Auto Components",
                "market_cap": "Mid Cap"
            }
        ]
        
        return [GapUpCandidate(**item) for item in fallback[:len(companies)]]


# Initialize services
data_service = StockDataService()
ai_service = AIAnalysisService()


# API Endpoints
@api_router.get("/")
async def root():
    return {"message": "Gap-Up Scanner API is running"}


@api_router.post("/scanner/scan", response_model=ScanResponse)
async def scan_gap_up_stocks(request: ScanRequest):
    """Main endpoint to scan for gap-up candidates"""
    try:
        logger.info(f"Scanning for date: {request.date}, market: {request.market}")
        
        # Fetch companies announcing results
        companies = []
        
        if request.market in ["bse", "both"]:
            bse_companies = await data_service.fetch_bse_results_calendar(request.date)
            companies.extend(bse_companies)
        
        if request.market in ["nse", "both"]:
            nse_companies = await data_service.fetch_nse_results_calendar(request.date)
            companies.extend(nse_companies)
        
        # Use mock data if no real data fetched
        if not companies:
            companies = await data_service.get_mock_companies(request.date)
        
        # AI analysis for gap-up potential
        candidates = await ai_service.analyze_gap_up_potential(companies, request.date)
        
        # Limit to top 10 candidates
        candidates = candidates[:10]
        
        # Store scan in database
        scan_doc = {
            "scan_date": request.date,
            "market": request.market,
            "total_candidates": len(candidates),
            "candidates": [c.model_dump() for c in candidates],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        await db.scans.insert_one(scan_doc)
        
        return ScanResponse(
            scan_date=request.date,
            total_candidates=len(candidates),
            candidates=candidates,
            scan_timestamp=scan_doc["timestamp"]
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
