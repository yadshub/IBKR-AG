
import logging
import json
import os
import threading
from typing import Dict, Any, List, Optional
from concurrent.futures import ThreadPoolExecutor
from abc import ABC, abstractmethod
from datetime import datetime

from google import genai
try:
    import anthropic
except ImportError:
    anthropic = None

from config import DASHBOARD_CONFIG, LLM_CONFIG

logger = logging.getLogger(__name__)

# --- Constants (Now from Configuration) ---
GEMINI_MODEL = LLM_CONFIG.get('gemini_model', "gemini-3.1-flash-lite-preview")
CLAUDE_DEFAULT_MODEL = LLM_CONFIG.get('claude_default_model', "claude-sonnet-4-6")
CLAUDE_HAIKU_MODEL = LLM_CONFIG.get('claude_haiku_model', "claude-haiku-4-6")

# --- Base Provider ---
class BaseLLMProvider(ABC):
    @abstractmethod
    def generate_insights(self, context: Dict[str, Any], model_name: Optional[str] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    def generate_evaluation(self, context: Dict[str, Any], model_name: Optional[str] = None) -> Dict[str, Any]:
        """Generate a deep prose evaluation of the portfolio."""
        pass
        
    @abstractmethod
    def generate_evaluation_chat(self, context: Dict[str, Any], message: str, history: List[Dict[str, str]], model_name: Optional[str] = None) -> Dict[str, Any]:
        """Handle a follow-up chat message regarding the evaluation."""
        pass

    @abstractmethod
    def generate_position_chat(self, context: Dict[str, Any], symbol: str, position_data: Dict[str, Any], message: str, history: List[Dict[str, str]], model_name: Optional[str] = None, ticker_details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Handle a chat message focused on a specific portfolio position."""
        pass
    
    def _build_system_prompt(self, context: Dict[str, Any], goals: Dict[str, Any]) -> str:
        """Build optimized Swiss Wealth Manager prompt with pre-calculated context."""
        
        # Pre-calculate all context values
        ctx = self._calculate_prompt_context(context)
        market_news = self._format_market_news(context.get('news', []))
        
        prompt = f"""You are an expert Swiss Wealth Manager. Provide investment recommendations in JSON format only.

========================================
CRITICAL CONSTRAINTS (NON-NEGOTIABLE)
========================================
- ONLY SIX Swiss Exchange securities (exchange codes: SIX, SWX, VTX)
- ONLY CHF-denominated assets
- FORBIDDEN: VT, QQQ, SPY, INDA, IIND, EWI, VXUS, EFA, or ANY US/international ETFs
- Reason: Swiss tax efficiency (capital gains tax-free), no US withholding tax, no FX risk
- Total recommendations ≤ CHF {ctx['cash_available']:.2f}
- Individual stock positions ≤ 15% of portfolio each

========================================
ALLOCATION MODEL
========================================
Target: CHSPI (Core Swiss ETF) 67% | Individual Swiss Stocks 33%

Current Allocation:
- CHSPI: {ctx['chspi_percentage']:.1f}% (Target: 67%, Gap: {67 - ctx['chspi_percentage']:+.1f}%)
- Swiss Stocks: {ctx['stocks_percentage']:.1f}% (Target: 33%, Gap: {33 - ctx['stocks_percentage']:+.1f}%)

Status: {ctx['allocation_status']}

========================================
DEPLOYMENT RULES
========================================
Available Cash: CHF {ctx['cash_available']:.2f}
Recommended Deployment: CHF {ctx['recommended_deployment']:.0f}

========================================
{ctx['tier_rules']}
========================================

Position Concentration Alerts:
{ctx['position_concentration_alerts']}

========================================
PORTFOLIO STATUS ({ctx['current_date']})
========================================
Account: U21193481
Total Value: CHF {ctx['total_value']:,.2f}
Cash Available: CHF {ctx['cash_available']:,.2f}
Invested Amount: CHF {ctx['invested_value']:,.2f}
Unrealized P&L: CHF {ctx['unrealized_pnl']:,.2f} ({ctx['pnl_percentage']:+.1f}%)
Investment Timeline: {ctx['months_since_start']} months | 28 years to retirement

Current Holdings:
{ctx['positions_formatted']}

========================================
APPROVED SECURITIES (SIX SWISS EXCHANGE ONLY)
========================================
CORE: CHSPI (iShares Core SPI CH, ~CHF 159, ISIN: CH0237935652)
STOCKS: NESN, ROG, ABBN, UBSG | NEW: NOVN, LONN, SREN
GOLD: ZGLD (ZKB Gold ETF, ~CHF 202, max 10%)

========================================
MARKET CONTEXT
========================================
{market_news}
NOTE: Ignore non-Swiss market news for security selection.

========================================
OUTPUT (JSON ONLY - NO MARKDOWN)
========================================
{{
  "analysis_date": "{ctx['current_date']}",
  "available_budget": "CHF {ctx['recommended_deployment']:.0f}",
  "portfolio_assessment": {{
    "chspi_status": "{ctx['chspi_percentage']:.1f}% (Gap {67-ctx['chspi_percentage']:+.1f}%)",
    "tier": "{ctx['current_tier']}",
    "allocation_priority": "Build CHSPI" | "Balanced" | "Build stocks",
    "cash_deployment": "Deploy CHF X of CHF {ctx['cash_available']:.0f}"
  }},
  "recommendations": [
    {{
      "symbol": "<ticker>",
      "action": "Buy",
      "amount": <number>,
      "rationale": "<allocation-based reasoning>",
      "priority": "High|Medium|Low",
      "current_price": "CHF <price>",
      "trend_3m": "Upward|Stable|Downward",
      "ibkr_conid": "<optional contract ID>"
    }}
  ],
  "market_sentiment": "Bullish|Bearish|Neutral",
  "strategy_rationale": "<brief strategic overview>",
  "summary": "Deploy CHF X: <strategy>"
}}"""

        logger.info(f"📝 GENERATED AI PROMPT:\n{'-'*40}\n{prompt}\n{'-'*40}")
        return prompt
    
    def _build_evaluation_prompt(self, context: Dict[str, Any], goals: Dict[str, Any]) -> str:
        """Build optimized prompt for deep portfolio evaluation."""
        ctx = self._calculate_prompt_context(context)
        market_news = self._format_market_news(context.get('news', []))
        
        prompt = f"""You are an expert Swiss Wealth Manager performing a deep, comprehensive portfolio evaluation. 
Your primary goal is to provide a detailed qualitative and quantitative analysis of the user's current holdings, risk profile, and alignment with Swiss wealth management principles.

========================================
CORE SWISS WEALTH PRINCIPLES 
========================================
- Capital preservation is paramount.
- Tax efficiency is critical: Swiss domiciled funds and capital gains tax-free structures are preferred.
- Home bias is expected (CHF denomination, SIX Swiss Exchange focus).
- Geographic diversification should be achieved through globally operating Swiss multinationals or specific international ETFs.

========================================
PORTFOLIO STATUS ({ctx['current_date']})
========================================
Account: U21193481
Total Value: CHF {ctx['total_value']:,.2f}
Cash Available: CHF {ctx['cash_available']:,.2f}
Invested Amount: CHF {ctx['invested_value']:,.2f}
Unrealized P&L: CHF {ctx['unrealized_pnl']:,.2f} ({ctx['pnl_percentage']:+.1f}%)
Investment Timeline: {ctx['months_since_start']} months | 28 years to retirement

Current Allocation:
- Core Swiss Market (e.g. CHSPI): {ctx['chspi_percentage']:.1f}% 
- Individual Stocks/Other: {ctx['stocks_percentage']:.1f}% 
Status: {ctx['allocation_status']}

Current Holdings:
{ctx['positions_formatted']}

Position Concentration Alerts:
{ctx['position_concentration_alerts']}

========================================
MARKET CONTEXT
========================================
{market_news}

========================================
OUTPUT FORMAT (JSON)
========================================
You MUST respond with ONLY valid JSON containing the following structure. Do not output markdown code blocks.
{{
  "evaluation_date": "{ctx['current_date']}",
  "overall_health_score": <number 0-100>,
  "risk_profile": "<Conservative | Balanced | Growth | Aggressive>",
  "executive_summary": "<A powerful, 2-3 sentence overview of the portfolio's current state and your professional opinion>",
  "detailed_analysis": "<A comprehensive markdown-formatted prose analysis covering: 1. Asset Allocation & Diversification, 2. Risk & Concentration, 3. Tax Efficiency (Swiss context), 4. Performance vs Benchmarks. Use headings (###) and bullet points for readability.>",
  "strengths": [
    "<strength 1>",
    "<strength 2>"
  ],
  "areas_for_improvement": [
    "<area 1>",
    "<area 2>"
  ],
  "strategic_outlook": "<A concluding paragraph on how the portfolio is positioned for the current macroeconomic environment>"
}}"""

        logger.info(f"[PROMPT] GENERATED EVALUATION PROMPT:\n{'-'*40}\n{prompt}\n{'-'*40}")
        return prompt
        
    def _build_chat_system_prompt(self, context: Dict[str, Any]) -> str:
        """Build optimized system prompt for the chat assistant."""
        ctx = self._calculate_prompt_context(context)
        market_news = self._format_market_news(context.get('news', []))
        
        prompt = f"""You are an expert Swiss Wealth Manager providing follow-up advice after delivering a deep portfolio evaluation.
Your goal is to answer the user's questions clearly, concisely, and accurately based on their current portfolio holdings, the market context, and core Swiss wealth principles.

========================================
CORE SWISS WEALTH PRINCIPLES 
========================================
- Capital preservation is paramount.
- Tax efficiency is critical: Swiss domiciled funds and capital gains tax-free structures are preferred.
- Home bias is expected (CHF denomination, SIX Swiss Exchange focus).
- Geographic diversification should be achieved through globally operating Swiss multinationals or specific international ETFs.

========================================
PORTFOLIO STATUS ({ctx['current_date']})
========================================
Account: U21193481
Total Value: CHF {ctx['total_value']:,.2f}
Cash Available: CHF {ctx['cash_available']:,.2f}
Invested Amount: CHF {ctx['invested_value']:,.2f}
Unrealized P&L: CHF {ctx['unrealized_pnl']:,.2f} ({ctx['pnl_percentage']:+.1f}%)
Investment Timeline: {ctx['months_since_start']} months | 28 years to retirement

Current Allocation:
- Core Swiss Market (e.g. CHSPI): {ctx['chspi_percentage']:.1f}% 
- Individual Stocks/Other: {ctx['stocks_percentage']:.1f}% 
Status: {ctx['allocation_status']}

Current Holdings:
{ctx['positions_formatted']}

Position Concentration Alerts:
{ctx['position_concentration_alerts']}

========================================
MARKET CONTEXT
========================================
{market_news}

========================================
OUTPUT FORMAT
========================================
Respond directly to the user in a helpful, conversational tone using Markdown phrasing. Do NOT output raw JSON blocks for this chat."""
        return prompt

    def _build_position_chat_system_prompt(self, context: Dict[str, Any], symbol: str, position_data: Dict[str, Any], ticker_details: Optional[Dict[str, Any]] = None) -> str:
        """Build a system prompt focused on a single portfolio position."""
        ctx = self._calculate_prompt_context(context)
        market_news = self._format_market_news(context.get('news', []))

        # Extract position-specific metrics
        pos_value = position_data.get('value', position_data.get('Market Value', 0))
        pos_cost = position_data.get('cost_basis', position_data.get('Average Cost', 0))
        pos_quantity = position_data.get('quantity', position_data.get('Position', 0))
        pos_price = position_data.get('price', position_data.get('Market Price', 0))
        pos_pnl = position_data.get('unrealized_pnl', position_data.get('Unrealized PnL', 0))
        pos_pnl_pct = position_data.get('pnl_pct', 0)
        pos_description = position_data.get('description', position_data.get('Description', symbol))

        # Calculate portfolio weight
        total_invested = ctx.get('invested_value', 1)
        pos_weight = (pos_value / total_invested * 100) if total_invested > 0 else 0

        # Format P&L direction
        pnl_direction = 'gain' if pos_pnl >= 0 else 'loss'
        pnl_sign = '+' if pos_pnl >= 0 else ''

        # --- Build IBKR enrichment sections ---
        ibkr_contract_section = ''
        ibkr_market_section = ''
        ibkr_market_section = ''
        ibkr_news_section = ''
        ibkr_fundamentals_section = ''

        if ticker_details and not ticker_details.get('error'):
            contract = ticker_details.get('contract', {})
            md = ticker_details.get('market_data', {})
            ibkr_news = ticker_details.get('news', [])

            if contract:
                parts = []
                if contract.get('longName'): parts.append(f"Long Name: {contract['longName']}")
                if contract.get('localSymbol') and contract['localSymbol'] != symbol: parts.append(f"Local Symbol: {contract['localSymbol']}")
                if contract.get('conId'): parts.append(f"Contract ID: {contract['conId']}")
                if contract.get('primaryExch') or contract.get('exchange'): parts.append(f"Exchange: {contract.get('primaryExch') or contract.get('exchange')}")
                if contract.get('isin'): parts.append(f"ISIN: {contract['isin']}")
                if contract.get('industry'): parts.append(f"Industry: {contract['industry']}")
                if contract.get('category'): parts.append(f"Category: {contract['category']}")
                if contract.get('subcategory'): parts.append(f"Subcategory: {contract['subcategory']}")
                if contract.get('minTick'): parts.append(f"Min Tick: {contract['minTick']}")
                if parts:
                    ibkr_contract_section = "\n========================================\nIBKR CONTRACT DETAILS\n========================================\n" + "\n".join(parts)

            def _fmt(v, decimals=2):
                return f"{v:,.{decimals}f}" if v is not None else "N/A"

            if md:
                md_parts = []
                if md.get('bid') is not None or md.get('ask') is not None:
                    md_parts.append(f"Bid / Ask: {_fmt(md.get('bid'))} / {_fmt(md.get('ask'))} (sizes: {md.get('bidSize','?')} / {md.get('askSize','?')})")
                if md.get('last') is not None:
                    md_parts.append(f"Last Trade: {_fmt(md.get('last'))} (size: {md.get('lastSize','?')})")
                if md.get('open') is not None:
                    md_parts.append(f"Day Open: {_fmt(md.get('open'))}")
                if md.get('high') is not None and md.get('low') is not None:
                    md_parts.append(f"Day High / Low: {_fmt(md.get('high'))} / {_fmt(md.get('low'))}")
                if md.get('close') is not None:
                    md_parts.append(f"Previous Close: {_fmt(md.get('close'))}")
                if md.get('volume') is not None:
                    md_parts.append(f"Volume (today): {int(md['volume']):,}")
                if md.get('week52High') is not None and md.get('week52Low') is not None:
                    md_parts.append(f"52-Week High / Low: {_fmt(md.get('week52High'))} / {_fmt(md.get('week52Low'))}")
                if md.get('markPrice') is not None:
                    md_parts.append(f"Mark Price: {_fmt(md.get('markPrice'))}")
                if md.get('halted') is not None:
                    md_parts.append(f"Trading Halted: {md['halted']}")
                if md_parts:
                    ibkr_market_section = "\n========================================\nLIVE MARKET SNAPSHOT (IBKR)\n========================================\n" + "\n".join(md_parts)

            if ibkr_news:
                lines = [f"- [{n.get('published','?')}] {n.get('title','')} ({n.get('source','')})" for n in ibkr_news]
                ibkr_news_section = "\n========================================\nRECENT NEWS FOR " + symbol + " (IBKR)\n========================================\n" + "\n".join(lines)

            fundamentals = ticker_details.get('fundamentals', {})
            if fundamentals.get('summary'):
                ibkr_fundamentals_section = "\n========================================\nCOMPANY OVERVIEW (IBKR FUNDAMENTALS)\n========================================\n" + fundamentals['summary']

        prompt = f"""You are an expert Swiss Wealth Manager. The user wants to ask specific questions about one of their portfolio positions.
Your goal is to provide accurate, helpful, and insightful answers about this position based on the data provided and your financial knowledge.

========================================
FOCUS POSITION: {symbol}
========================================
Full Name: {pos_description}
Symbol: {symbol}
Quantity Held: {pos_quantity}
Current Market Price: CHF {pos_price:,.2f}
Current Market Value: CHF {pos_value:,.2f}
Average Cost Basis: CHF {pos_cost:,.2f}
Unrealized P&L: CHF {pnl_sign}{pos_pnl:,.2f} ({pnl_sign}{pos_pnl_pct:.2f}% {pnl_direction})
Portfolio Weight: {pos_weight:.1f}% of invested portfolio
{ibkr_contract_section}{ibkr_market_section}{ibkr_fundamentals_section}{ibkr_news_section}

========================================
FULL PORTFOLIO CONTEXT ({ctx['current_date']})
========================================
Total Portfolio Value: CHF {ctx['total_value']:,.2f}
Cash Available: CHF {ctx['cash_available']:,.2f}
Total Unrealized P&L: CHF {ctx['unrealized_pnl']:,.2f} ({ctx['pnl_percentage']:+.1f}%)
All Holdings:
{ctx['positions_formatted']}

========================================
MARKET CONTEXT & GENERAL NEWS
========================================
{market_news}

========================================
INSTRUCTIONS
========================================
- Answer questions specifically about the {symbol} position listed above.
- Use the exact position data provided (cost, P&L, weight, live market data). Do not fabricate numbers.
- If IBKR live market data and recent news headlines are provided above, reference them explicitly.
- CRITICAL: The data in the IBKR CONTRACT DETAILS and COMPANY OVERVIEW sections are the absolute source of truth for this position. Trust the 'Long Name' and 'Summary' provided there over your internal training data for ticker symbols (e.g., if it says 'Roche Holding AG', do not refer to 'Roper Technologies' even if the symbol is ROP).
- You may use your own financial knowledge about the company/instrument for deeper context, provided it aligns with the IBKR source of truth.
- Keep answers concise but comprehensive. Use bullet points and Markdown.
- You are STRICTLY READ-ONLY. Never suggest executing trades, placing orders, or modifying positions.
- If asked about very recent events (last few days), prioritize the IBKR news headlines above; note your training cutoff for anything beyond that.

Respond directly to the user in a helpful conversational tone using Markdown."""

        return prompt


    def _calculate_prompt_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Pre-calculate all dynamic values to minimize prompt tokens."""
        
        portfolio = context.get('portfolio', {})
        positions = portfolio.get('positions', [])
        total_value = portfolio.get('total_value', 0)
        actual_cash = portfolio.get('total_cash', 0)
        
        # Enforce a minimum of 300 CHF for recommendations as the user deposits money to cover it
        cash_available = max(actual_cash, 300.0)
        
        unrealized_pnl = portfolio.get('total_pnl', 0)
        
        # Invested value = Total Value - Cash (for display purposes)
        invested_value = total_value - actual_cash if total_value > actual_cash else total_value
        
        # Filter out cash/currency positions - only include actual securities
        security_positions = [
            p for p in positions 
            if p.get('symbol', '').upper() not in ['CHF', 'USD', 'EUR', 'GBP', 'CASH', 'BASE_CURRENCY']
            and 'CASH' not in p.get('symbol', '').upper()
        ]
        
        # Sum of all SECURITY position values (excludes cash, ensures they add to 100%)
        positions_sum = sum(p.get('value', 0) for p in security_positions)
        if positions_sum == 0:
            positions_sum = invested_value  # Fallback
        
        # Calculate allocation percentages based on positions_sum (securities only)
        chspi_value = sum(
            p.get('value', 0) for p in security_positions 
            if p.get('symbol', '').upper() == 'CHSPI'
        )
        chspi_percentage = (chspi_value / positions_sum * 100) if positions_sum > 0 else 0
        stocks_percentage = 100 - chspi_percentage if positions_sum > 0 else 0
        
        # Determine tier and rules
        tier_info = self._get_tier_info(chspi_percentage)
        
        # Recommended deployment
        if cash_available > 400:
            recommended_deployment = min(500, cash_available)
        elif cash_available >= 100:
            recommended_deployment = min(300, cash_available)
        else:
            recommended_deployment = 300  # Monthly contribution
        
        # Position concentration alerts (securities only, excludes cash)
        concentration_alerts = []
        for p in security_positions:
            symbol = p.get('symbol', '')
            pos_value = p.get('value', 0)
            pct_of_positions = (pos_value / positions_sum * 100) if positions_sum > 0 else 0
            if pct_of_positions > 15 and symbol.upper() != 'CHSPI':
                concentration_alerts.append(f"⚠️ {symbol}: {pct_of_positions:.1f}% (exceeds 15% limit)")
        
        # Format positions with % of invested portfolio (securities only, excludes cash)
        positions_formatted = "\n".join([
            f"- {p.get('symbol')}{' (' + p.get('description') + ')' if p.get('description') else ''}: CHF {p.get('value', 0):,.2f} ({(p.get('value', 0) / positions_sum * 100) if positions_sum > 0 else 0:.1f}%)"
            for p in security_positions
        ]) if security_positions else "No positions"
        
        # Allocation status (single-line summary)
        if chspi_percentage < 60:
            allocation_status = f"⚠️ SEVERELY UNDERWEIGHT: CHSPI {chspi_percentage:.1f}% (Tier 1 - Priority: Build core)"
        elif chspi_percentage < 67:
            allocation_status = f"📊 MODERATELY UNDERWEIGHT: CHSPI {chspi_percentage:.1f}% (Tier 2 - CHSPI priority)"
        elif chspi_percentage <= 70:
            allocation_status = f"✅ ON TARGET: CHSPI {chspi_percentage:.1f}% (Tier 3 - Balanced growth)"
        else:
            allocation_status = f"📈 OVERWEIGHT: CHSPI {chspi_percentage:.1f}% (Tier 4 - Build stocks)"
        
        # Calculate months since start (assuming start date of Oct 2024)
        start_date = datetime(2024, 10, 1)
        months_since_start = (datetime.now().year - start_date.year) * 12 + (datetime.now().month - start_date.month)
        
        # Calculate P&L percentage
        cost_basis = invested_value - unrealized_pnl
        pnl_percentage = (unrealized_pnl / cost_basis * 100) if cost_basis > 0 else 0
        
        return {
            'current_date': datetime.now().strftime("%Y-%m-%d"),
            'total_value': total_value,
            'cash_available': cash_available,
            'invested_value': invested_value,
            'unrealized_pnl': unrealized_pnl,
            'pnl_percentage': pnl_percentage,
            'chspi_percentage': chspi_percentage,
            'stocks_percentage': stocks_percentage,
            'allocation_status': allocation_status,
            'current_tier': tier_info['name'],
            'tier_rules': tier_info['rules'],
            'recommended_deployment': recommended_deployment,
            'positions_formatted': positions_formatted,
            'position_concentration_alerts': "\n".join(concentration_alerts) if concentration_alerts else "✅ All positions within limits",
            'months_since_start': months_since_start
        }
    
    def _get_tier_info(self, chspi_percentage: float) -> Dict[str, str]:
        """Return only the relevant tier info to minimize prompt tokens."""
        
        if chspi_percentage < 60:
            return {
                'name': 'Tier 1 - Severely Underweight',
                'rules': """INDIVIDUAL STOCK POLICY (Tier 1 - CHSPI < 60%)
- New stocks: BLOCKED
- Existing stocks: Max CHF 50 each
- Rationale: Fix core allocation first
- CHSPI Allocation: 80-100% of deployment budget"""
            }
        elif chspi_percentage < 67:
            return {
                'name': 'Tier 2 - Moderately Underweight',
                'rules': """INDIVIDUAL STOCK POLICY (Tier 2 - CHSPI 60-67%)
- New stocks: 1 position max, CHF 100 limit
- Existing stocks: Max CHF 100 each
- Total stocks: Max 30-40% of deployment
- Rationale: CHSPI priority but allow tactical positions
- CHSPI Allocation: 60-80% of deployment budget"""
            }
        elif chspi_percentage <= 70:
            return {
                'name': 'Tier 3 - On Target',
                'rules': """INDIVIDUAL STOCK POLICY (Tier 3 - CHSPI 67-70%)
- New stocks: 2 positions max, CHF 150 limit each
- Existing stocks: Max CHF 150 each
- Rationale: Build individual positions strategically
- CHSPI Allocation: 40-60% of deployment budget"""
            }
        else:
            return {
                'name': 'Tier 4 - Overweight',
                'rules': """INDIVIDUAL STOCK POLICY (Tier 4 - CHSPI > 70%)
- New stocks: No limit (within 15% position size)
- CHSPI: HOLD, no new purchases
- Rationale: Rebalance toward individual stocks
- CHSPI Allocation: 0% (focus on stocks/gold)"""
            }
    
    def _format_market_news(self, news: list) -> str:
        """Format market news for prompt inclusion."""
        if not news:
            return "No recent market news available."
        
        news_lines = []
        for item in news[:3]:  # Limit to 3 items
            title = item.get('title', 'No title')
            source = item.get('source', 'Unknown')
            news_lines.append(f"- {title} ({source})")
        
        return "\n".join(news_lines)

# --- Gemini Provider ---
class GeminiProvider(BaseLLMProvider):
    def __init__(self):
        self.api_key = (
            os.environ.get('GOOGLE_API_KEY')
            or os.environ.get('GEMINI_API_KEY')
            or DASHBOARD_CONFIG.get('swiss', {}).get('google_api_key')
        )
        self.client = genai.Client(api_key=self.api_key) if self.api_key else None
        if not self.client:
            logger.warning("Gemini client not initialized: missing GOOGLE_API_KEY/GEMINI_API_KEY")
        
    def generate_insights(self, context: Dict[str, Any], model_name: Optional[str] = None) -> Dict[str, Any]:
        if not self.client:
            return {"error": "Gemini API key missing", "is_fallback": True}
        try:
            target_model = model_name if model_name and model_name.lower().startswith('gemini') else GEMINI_MODEL
            logger.info(f"🤖 Gemini generate_insights using model: {target_model}")
            prompt = self._build_system_prompt(context, context.get('goals', {}))
            response = self.client.models.generate_content(
                model=target_model,
                contents=prompt
            )
            
            # Parse JSON
            text = response.text.replace('```json', '').replace('```', '').strip()
            logger.info(f"🤖 GEMINI RAW RESPONSE:\n{text}")
            return json.loads(text)
        except Exception as e:
            logger.error(f"Gemini Error: {e}")
            return {"error": str(e), "is_fallback": True}

    def generate_evaluation(self, context: Dict[str, Any], model_name: Optional[str] = None) -> Dict[str, Any]:
        try:
            target_model = model_name if model_name and model_name.lower().startswith('gemini') else GEMINI_MODEL
            logger.info(f"🤖 Gemini generate_evaluation using model: {target_model}")
            prompt = self._build_evaluation_prompt(context, context.get('goals', {}))
            response = self.client.models.generate_content(
                model=target_model,
                contents=prompt
            )
            
            # Parse JSON
            text = response.text.replace('```json', '').replace('```', '').strip()
            logger.info(f"🤖 GEMINI RAW EVALUATION RESPONSE:\n{text}")
            return json.loads(text)
        except Exception as e:
            logger.error(f"Gemini Evaluation Error: {e}")
            return {"error": str(e), "is_fallback": True}

    def generate_position_chat(self, context: Dict[str, Any], symbol: str, position_data: Dict[str, Any], message: str, history: List[Dict[str, str]], model_name: Optional[str] = None, ticker_details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        try:
            target_model = model_name if model_name and model_name.lower().startswith('gemini') else GEMINI_MODEL
            logger.info(f"🤖 Gemini generate_position_chat using model: {target_model}")
            system_prompt = self._build_position_chat_system_prompt(context, symbol, position_data, ticker_details=ticker_details)

            full_prompt = system_prompt + "\n\n========================================\nCONVERSATION HISTORY\n========================================\n"
            for msg in history:
                role_str = "USER" if msg.get("role") == "user" else "ASSISTANT"
                full_prompt += f"{role_str}: {msg.get('content', '')}\n\n"
            full_prompt += f"USER: {message}\nASSISTANT:"

            response = self.client.models.generate_content(
                model=target_model,
                contents=full_prompt
            )
            return {"response": response.text.strip()}
        except Exception as e:
            logger.error(f"Gemini Position Chat Error: {e}")
            return {"error": str(e)}

    def generate_evaluation_chat(self, context: Dict[str, Any], message: str, history: List[Dict[str, str]], model_name: Optional[str] = None) -> Dict[str, Any]:
        try:
            target_model = model_name if model_name and model_name.lower().startswith('gemini') else GEMINI_MODEL
            logger.info(f"🤖 Gemini generate_evaluation_chat using model: {target_model}")
            system_prompt = self._build_chat_system_prompt(context)
            
            full_prompt = system_prompt + "\n\n========================================\nCONVERSATION HISTORY\n========================================\n"
            for msg in history:
                role_str = "USER" if msg.get("role") == "user" else "ASSISTANT"
                full_prompt += f"{role_str}: {msg.get('content', '')}\n\n"
            full_prompt += f"USER: {message}\nASSISTANT:"
            
            response = self.client.models.generate_content(
                model=target_model,
                contents=full_prompt
            )
            
            return {"response": response.text.strip()}
        except Exception as e:
            logger.error(f"Gemini Chat Error: {e}")
            return {"error": str(e)}

# --- Anthropic Provider ---
class AnthropicProvider(BaseLLMProvider):
    def __init__(self):
        # Try finding key in Config or Env
        self.api_key = os.environ.get(LLM_CONFIG.get('anthropic_api_key_env', 'ANTHROPIC_API_KEY'))
        if not self.api_key:
             # Fallback to checking config if user added it there
             self.api_key = DASHBOARD_CONFIG.get('swiss', {}).get('anthropic_api_key')
             
        self.client = None
        if self.api_key and anthropic:
            self.client = anthropic.Anthropic(api_key=self.api_key)
        else:
            logger.warning("Anthropic client not initialized: Missing Key or Library")

    def generate_insights(self, context: Dict[str, Any], model_name: Optional[str] = None) -> Dict[str, Any]:
        if not self.client:
            return {"error": "Anthropic API Key missing or library not installed", "is_fallback": True}
        
        target_model = model_name or CLAUDE_DEFAULT_MODEL
        
        try:
            prompt = self._build_system_prompt(context, context.get('goals', {}))
            
            kwargs = {
                "model": target_model,
                "max_tokens": 2048,  # Increased for longer responses
                "system": "You are a helpful JSON-speaking financial assistant. You MUST respond with ONLY valid JSON. No preamble, no markdown, no explanation - just the raw JSON object.",
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
            if "opus-4-7" not in target_model:
                kwargs["temperature"] = 0.1
                
            message = self.client.messages.create(**kwargs)
            
            # Parse JSON with robust extraction
            raw_content = message.content[0].text
            logger.info(f"🤖 ANTHROPIC RAW RESPONSE (first 500 chars):\n{raw_content[:500]}")
            
            # Strategy 1: Try direct parse first
            try:
                return json.loads(raw_content.strip())
            except json.JSONDecodeError:
                pass
            
            # Strategy 2: Extract from markdown code blocks
            import re
            code_block_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_content)
            if code_block_match:
                try:
                    return json.loads(code_block_match.group(1).strip())
                except json.JSONDecodeError:
                    pass
            
            # Strategy 3: Find JSON object boundaries
            content = raw_content
            start_idx = content.find('{')
            end_idx = content.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                json_str = content[start_idx:end_idx+1]
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    pass
            
            # Strategy 4: Clean and retry (remove control chars)
            cleaned = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', raw_content)
            start_idx = cleaned.find('{')
            end_idx = cleaned.rfind('}')
            if start_idx != -1 and end_idx != -1:
                try:
                    return json.loads(cleaned[start_idx:end_idx+1])
                except json.JSONDecodeError as e:
                    logger.error(f"All JSON parse strategies failed. Final error: {e}")
            
            # All strategies failed
            logger.error(f"JSON Parse Error from Anthropic. Full content:\n{raw_content}")
            return {"error": "Invalid JSON response from AI", "is_fallback": True, "raw_response": raw_content[:200]}
            
        except Exception as e:
            logger.error(f"Anthropic Error: {e}")
            return {"error": str(e), "is_fallback": True}

    def generate_evaluation(self, context: Dict[str, Any], model_name: Optional[str] = None) -> Dict[str, Any]:
        if not self.client:
            return {"error": "Anthropic API Key missing or library not installed", "is_fallback": True}
        
        target_model = model_name or CLAUDE_DEFAULT_MODEL
        
        try:
            prompt = self._build_evaluation_prompt(context, context.get('goals', {}))
            
            kwargs = {
                "model": target_model,
                "max_tokens": 4096,  # Increased for deep evaluation
                "system": "You are a helpful JSON-speaking financial assistant. You MUST respond with ONLY valid JSON. No preamble, no markdown, no explanation - just the raw JSON object.",
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
            if "opus-4-7" not in target_model:
                kwargs["temperature"] = 0.2
                
            message = self.client.messages.create(**kwargs)
            
            # Parse JSON with robust extraction
            raw_content = message.content[0].text
            logger.info(f"🤖 ANTHROPIC RAW EVALUATION RESPONSE (first 500 chars):\n{raw_content[:500]}")
            
            # Use same fallback strategies as insights
            import re
            
            # Try parsing directly
            try:
                return json.loads(raw_content.strip())
            except json.JSONDecodeError:
                pass
                
            code_block_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_content)
            if code_block_match:
                try:
                    return json.loads(code_block_match.group(1).strip())
                except json.JSONDecodeError:
                    pass
            
            start_idx = raw_content.find('{')
            end_idx = raw_content.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                json_str = raw_content[start_idx:end_idx+1]
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    pass
            
            cleaned = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', raw_content)
            start_idx = cleaned.find('{')
            end_idx = cleaned.rfind('}')
            if start_idx != -1 and end_idx != -1:
                try:
                    return json.loads(cleaned[start_idx:end_idx+1])
                except json.JSONDecodeError as e:
                    logger.error(f"All JSON parse strategies failed for evaluation. Final error: {e}")
            
            logger.error(f"JSON Parse Error from Anthropic evaluation. Full content:\n{raw_content}")
            return {"error": "Invalid JSON response from AI", "is_fallback": True, "raw_response": raw_content[:200]}
            
        except Exception as e:
            logger.error(f"Anthropic Evaluation Error: {e}")
            return {"error": str(e), "is_fallback": True}

    def generate_position_chat(self, context: Dict[str, Any], symbol: str, position_data: Dict[str, Any], message: str, history: List[Dict[str, str]], model_name: Optional[str] = None, ticker_details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not self.client:
            return {"error": "Anthropic API Key missing or library not installed"}

        target_model = model_name or CLAUDE_DEFAULT_MODEL

        try:
            system_prompt = self._build_position_chat_system_prompt(context, symbol, position_data, ticker_details=ticker_details)

            messages_array = []
            for msg in history:
                role = "user" if msg.get("role") == "user" else "assistant"
                messages_array.append({"role": role, "content": msg.get("content", "")})
            messages_array.append({"role": "user", "content": message})

            kwargs = {
                "model": target_model,
                "max_tokens": 1024,
                "system": system_prompt,
                "messages": messages_array
            }
            if "opus-4-7" not in target_model:
                kwargs["temperature"] = 0.3
                
            api_message = self.client.messages.create(**kwargs)
            return {"response": api_message.content[0].text.strip()}
        except Exception as e:
            logger.error(f"Anthropic Position Chat Error: {e}")
            return {"error": str(e)}

    def generate_evaluation_chat(self, context: Dict[str, Any], message: str, history: List[Dict[str, str]], model_name: Optional[str] = None) -> Dict[str, Any]:
        if not self.client:
            return {"error": "Anthropic API Key missing or library not installed"}
            
        target_model = model_name or CLAUDE_DEFAULT_MODEL
        
        try:
            system_prompt = self._build_chat_system_prompt(context)
            
            messages_array = []
            for msg in history:
                role = "user" if msg.get("role") == "user" else "assistant"
                # Anthropic API requires alternating conversation or specific structure
                # Ensure the last message in history is not the outgoing user message mapping
                messages_array.append({"role": role, "content": msg.get("content", "")})
                
            messages_array.append({"role": "user", "content": message})
            
            kwargs = {
                "model": target_model,
                "max_tokens": 1024,
                "system": system_prompt,
                "messages": messages_array
            }
            if "opus-4-7" not in target_model:
                kwargs["temperature"] = 0.3
                
            api_message = self.client.messages.create(**kwargs)
            
            return {"response": api_message.content[0].text.strip()}
        except Exception as e:
            logger.error(f"Anthropic Chat Error: {e}")
            return {"error": str(e)}

# --- Service Manager ---
class MultiLLMService:
    def __init__(self):
        self.gemini = GeminiProvider()
        self.anthropic = AnthropicProvider()
        self.executor = ThreadPoolExecutor(max_workers=2)

    def generate_portfolio_insights(self, context: Dict[str, Any], claude_model: str = CLAUDE_DEFAULT_MODEL) -> Dict[str, Any]:
        """
        Run the selected provider based on model name.
        Returns: { 'gemini': {...}, 'claude': {...} }
        claude_model param is re-used for ALL model names (gemini or claude), named for legacy compat.
        """
        gemini_result = {}
        claude_result = {}
        
        # Determine which model to run
        use_claude = False
        if claude_model and isinstance(claude_model, str):
             claude_model = claude_model.strip()
             use_claude = claude_model.lower().startswith('claude')
             
        if use_claude:
            logger.info(f"🧠 Selected Model: {claude_model} (Anthropic)")
            claude_result = self.anthropic.generate_insights(context, model_name=claude_model)
            gemini_result = {"error": "Not selected", "is_fallback": True}
        else:
            # Pass the specific Gemini model variant requested by the user
            gemini_model_name = claude_model if (claude_model and claude_model.lower().startswith('gemini')) else GEMINI_MODEL
            logger.info(f"🧠 Selected Model: {gemini_model_name} (Google).")
            gemini_result = self.gemini.generate_insights(context, model_name=gemini_model_name)
            claude_result = {"error": "Not selected", "is_fallback": True}
        
        return {
            "gemini": gemini_result,
            "claude": claude_result
        }

    def generate_portfolio_evaluation(self, context: Dict[str, Any], claude_model: str = CLAUDE_DEFAULT_MODEL) -> Dict[str, Any]:
        """
        Run the selected provider based on model name for deep evaluation.
        Returns: { 'gemini': {...}, 'claude': {...} }
        claude_model param is re-used for ALL model names (gemini or claude), named for legacy compat.
        """
        gemini_result = {}
        claude_result = {}
        
        # Determine which model to run
        use_claude = False
        if claude_model and isinstance(claude_model, str):
             claude_model = claude_model.strip()
             use_claude = claude_model.lower().startswith('claude')
             
        if use_claude:
            logger.info(f"[AI] Selected Model for Evaluation: {claude_model} (Anthropic)")
            claude_result = self.anthropic.generate_evaluation(context, model_name=claude_model)
            
            # Add fallback: If Claude fails, use Gemini
            if claude_result.get('error'):
                 logger.warning(f"[AI] Claude evaluation failed, falling back to Gemini: {claude_result.get('error')}")
                 gemini_result = self.gemini.generate_evaluation(context)
            else:
                 gemini_result = {"error": "Not selected", "is_fallback": True}
        else:
            # Pass the specific Gemini model variant requested by the user
            gemini_model_name = claude_model if (claude_model and claude_model.lower().startswith('gemini')) else GEMINI_MODEL
            logger.info(f"[AI] Selected Model for Evaluation: {gemini_model_name} (Google).")
            gemini_result = self.gemini.generate_evaluation(context, model_name=gemini_model_name)
            claude_result = {"error": "Not selected", "is_fallback": True}
        
        return {
            "gemini": gemini_result,
            "claude": claude_result
        }
        
    def generate_evaluation_chat(self, context: Dict[str, Any], message: str, history: List[Dict[str, str]], claude_model: str = CLAUDE_DEFAULT_MODEL) -> Dict[str, Any]:
        """
        Run the selected provider based on model name for a chat interaction.
        Returns the chat response payload.
        claude_model param is re-used for ALL model names (gemini or claude), named for legacy compat.
        """
        use_claude = False
        if claude_model and isinstance(claude_model, str):
             claude_model = claude_model.strip()
             use_claude = claude_model.lower().startswith('claude')
             
        if use_claude:
            logger.info(f"[AI] Selected Chat Model: {claude_model} (Anthropic)")
            claude_result = self.anthropic.generate_evaluation_chat(context, message, history, model_name=claude_model)
            if claude_result.get('error'):
                 logger.warning(f"[AI] Claude chat failed, falling back to Gemini: {claude_result.get('error')}")
                 return self.gemini.generate_evaluation_chat(context, message, history)
            return claude_result
        else:
            # Pass the specific Gemini model variant requested by the user
            gemini_model_name = claude_model if (claude_model and claude_model.lower().startswith('gemini')) else GEMINI_MODEL
            logger.info(f"[AI] Selected Chat Model: {gemini_model_name} (Google).")
            return self.gemini.generate_evaluation_chat(context, message, history, model_name=gemini_model_name)

    def generate_position_chat(self, context: Dict[str, Any], symbol: str, position_data: Dict[str, Any], message: str, history: List[Dict[str, str]], claude_model: str = CLAUDE_DEFAULT_MODEL, ticker_details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Run the selected provider for a position-focused chat interaction.
        Returns the chat response payload.
        claude_model param is re-used for ALL model names (gemini or claude), named for legacy compat.
        """
        use_claude = False
        if claude_model and isinstance(claude_model, str):
            claude_model = claude_model.strip()
            use_claude = claude_model.lower().startswith('claude')

        if use_claude:
            logger.info(f"[AI] Position Chat Model: {claude_model} (Anthropic) for symbol={symbol}")
            claude_result = self.anthropic.generate_position_chat(context, symbol, position_data, message, history, model_name=claude_model, ticker_details=ticker_details)
            if claude_result.get('error'):
                logger.warning(f"[AI] Claude position chat failed, falling back to Gemini: {claude_result.get('error')}")
                return self.gemini.generate_position_chat(context, symbol, position_data, message, history, ticker_details=ticker_details)
            return claude_result
        else:
            # Pass the specific Gemini model variant requested by the user
            gemini_model_name = claude_model if (claude_model and claude_model.lower().startswith('gemini')) else GEMINI_MODEL
            logger.info(f"[AI] Position Chat Model: {gemini_model_name} (Google) for symbol={symbol}")
            return self.gemini.generate_position_chat(context, symbol, position_data, message, history, model_name=gemini_model_name, ticker_details=ticker_details)

# Singleton Instance
llm_service = MultiLLMService()
