
import logging
import requests
from typing import List, Dict, Any
from datetime import datetime
import xml.etree.ElementTree as ET
import sys
import os
import threading

# Ensure we can import from parent directory if needed
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from ibkr_connector import get_ibkr_connector

logger = logging.getLogger(__name__)

def get_financial_news(limit: int = 8) -> List[Dict[str, Any]]:
    """Fetch latest financial news from multiple sources"""
    """Fetch latest financial news from multiple sources"""
    news_items = []
    
    # 1. Fetch IBKR Curated News (High Priority)
    try:
        if threading.current_thread() is threading.main_thread():
            connector = get_ibkr_connector()
            if connector.connected:
                ib_news = connector.get_market_news(limit=5)
                if ib_news:
                    logger.info(f"Fetched {len(ib_news)} news items from IBKR")
                    news_items.extend(ib_news)
        else:
            logger.info("Skipping IBKR news fetch because executing in background thread (preventing ib-insync deadlock)")
    except Exception as e:
        logger.warning(f"Could not fetch IBKR news: {e}")

    # 2. Fetch Web RSS Feeds
    web_news = []
    
    # Try multiple news sources
    # Try multiple news sources
    news_sources = [
        ("https://www.finews.com/news/english-news?format=feed&type=rss", "Finews.com (Swiss)"),
        ("https://www.swissinfo.ch/eng/business/rss", "Swissinfo Business"),
        ("https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664", "CNBC Finance"),
        ("https://feeds.bloomberg.com/markets/news.rss", "Bloomberg"),
        ("https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", "NYT Business"),
    ]
    
    for url, source_name in news_sources:
        try:
            logger.info(f"Trying to fetch news from {source_name}...")
            response = requests.get(url, timeout=15, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            })
            
            if response.status_code == 200:
                logger.info(f"Successfully got response from {source_name}")
                # Simple RSS parsing without feedparser
                root = ET.fromstring(response.content)
                
                for item in root.findall(".//item")[:limit]:  # Get first 'limit' items
                    title = item.find("title")
                    link = item.find("link") 
                    pub_date = item.find("pubDate")
                    description = item.find("description")
                    
                    if title is not None and title.text:
                        web_news.append({
                            'title': title.text.strip(),
                            'link': link.text if link and link.text else '#',
                            'published': pub_date.text[:16] if pub_date and pub_date.text else 'Recent',
                            'summary': (description.text[:180] + '...' if description and description.text and len(description.text) > 180 
                                      else description.text if description and description.text 
                                      else f'Financial news from {source_name}'),
                            'source': source_name
                        })
                
                if web_news:
                    logger.info(f"Successfully fetched {len(web_news)} news items from {source_name}")
                    news_items.extend(web_news)
                    break  # Success, no need to try other sources
                    
            else:
                logger.warning(f"{source_name} returned status {response.status_code}: {response.text[:100]}")
                
        except Exception as e:
            logger.warning(f"Error fetching news from {source_name}: {e}")
            continue
    
    # If no news from any source, return informative fallback
    if not news_items:
        logger.error("All news sources failed, using fallback news")
        news_items = [
            {
                'title': 'Swiss Markets Continue Strong Performance',
                'summary': 'Swiss equity markets showing resilience with SPI and SMI maintaining steady growth. ETF investments in CHSPI and Swiss blue chips remain attractive for long-term portfolios.',
                'link': '#',
                'published': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'source': 'Market Summary'
            },
            {
                'title': 'Global Markets Update',
                'summary': 'International markets showing mixed signals. Diversified portfolio approach recommended with focus on Swiss stability and international exposure.',
                'link': '#', 
                'published': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'source': 'Global Analysis'
            },
            {
                'title': 'News Service Temporarily Limited',
                'summary': 'Financial news feeds are experiencing high demand. Please check back later for live market updates or refresh the news section.',
                'link': '#',
                'published': datetime.now().strftime('%Y-%m-%d %H:%M'),
                'source': 'System Notice'
            }
        ]
    
    return news_items
