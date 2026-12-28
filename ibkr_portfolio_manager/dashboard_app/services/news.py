"""Financial news aggregation with 5-minute TTL caching, HTML stripping, RSS & Atom support."""

from __future__ import annotations

import html
import logging
import os
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any, Dict, List

import requests

# Ensure parent directory is importable when executed standalone
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from ibkr_connector import get_ibkr_connector

logger = logging.getLogger(__name__)

_CACHE_TTL_SECONDS = 300.0
_CACHE_LOCK = threading.Lock()
_NEWS_CACHE: Dict[str, Any] = {"timestamp": 0.0, "items": []}

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _clean_text(raw: str, max_len: int = 180) -> str:
    if not raw:
        return ""
    stripped = _HTML_TAG_RE.sub(" ", raw)
    unescaped = html.unescape(stripped)
    compact = re.sub(r"\s+", " ", unescaped).strip()
    if len(compact) > max_len:
        return compact[: max_len - 3].rstrip() + "..."
    return compact


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_feed(content: bytes, source_name: str, limit: int) -> List[Dict[str, Any]]:
    """Parse either RSS 2.0 (<item>) or Atom (<entry>) XML feeds."""
    root = ET.fromstring(content)
    parsed: List[Dict[str, Any]] = []

    for elem in root.iter():
        tag = _local_tag(elem.tag)
        if tag == "item":
            title_el = next((c for c in elem if _local_tag(c.tag) == "title"), None)
            link_el = next((c for c in elem if _local_tag(c.tag) == "link"), None)
            pub_el = next((c for c in elem if _local_tag(c.tag) == "pubDate"), None)
            desc_el = next((c for c in elem if _local_tag(c.tag) == "description"), None)
            title = _clean_text(title_el.text if title_el is not None and title_el.text else "", max_len=240)
            if not title:
                continue
            link = (link_el.text or "#").strip() if link_el is not None else "#"
            pub = (pub_el.text or "Recent").strip()[:22] if pub_el is not None else "Recent"
            summary = _clean_text(desc_el.text if desc_el is not None and desc_el.text else "") or f"Financial news from {source_name}"
            parsed.append({"title": title, "link": link, "published": pub, "summary": summary, "source": source_name})
        elif tag == "entry":
            title_el = next((c for c in elem if _local_tag(c.tag) == "title"), None)
            link_el = next((c for c in elem if _local_tag(c.tag) == "link"), None)
            pub_el = next((c for c in elem if _local_tag(c.tag) in ("updated", "published")), None)
            desc_el = next((c for c in elem if _local_tag(c.tag) in ("summary", "content")), None)
            title = _clean_text(title_el.text if title_el is not None and title_el.text else "", max_len=240)
            if not title:
                continue
            link = (link_el.attrib.get("href") if link_el is not None else None) or "#"
            pub = (pub_el.text or "Recent").strip()[:16] if pub_el is not None else "Recent"
            summary = _clean_text(desc_el.text if desc_el is not None and desc_el.text else "") or f"Financial news from {source_name}"
            parsed.append({"title": title, "link": link, "published": pub, "summary": summary, "source": source_name})

        if len(parsed) >= limit:
            break

    return parsed


def get_financial_news(limit: int = 8, force_refresh: bool = False) -> List[Dict[str, Any]]:
    """Fetch latest financial news from IBKR + RSS/Atom feeds with TTL cache."""
    limit = max(1, int(limit))
    now = time.monotonic()

    if not force_refresh:
        with _CACHE_LOCK:
            cached = _NEWS_CACHE.get("items") or []
            if cached and (now - float(_NEWS_CACHE.get("timestamp", 0.0))) < _CACHE_TTL_SECONDS:
                return list(cached[:limit])

    news_items: List[Dict[str, Any]] = []

    # 1. IBKR Curated News (main thread only to avoid ib-insync deadlocks)
    try:
        if threading.current_thread() is threading.main_thread():
            connector = get_ibkr_connector()
            if connector.connected:
                ib_news = connector.get_market_news(limit=limit)
                if ib_news:
                    logger.info("Fetched %d news items from IBKR", len(ib_news))
                    news_items.extend(ib_news[:limit])
    except Exception as exc:
        logger.warning("Could not fetch IBKR news: %s", exc)

    # 2. Fetch Web RSS/Atom Feeds if more items needed
    remaining = max(0, limit - len(news_items))
    if remaining > 0:
        news_sources = [
            ("https://www.finews.com/news/english-news?format=feed&type=rss", "Finews.com (Swiss)"),
            ("https://www.swissinfo.ch/eng/business/rss", "Swissinfo Business"),
            ("https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664", "CNBC Finance"),
            ("https://feeds.bloomberg.com/markets/news.rss", "Bloomberg"),
            ("https://rss.nytimes.com/services/xml/rss/nyt/Business.xml", "NYT Business"),
        ]

        for url, source_name in news_sources:
            try:
                response = requests.get(
                    url,
                    timeout=8,
                    headers={"User-Agent": "Mozilla/5.0 (compatible; IBKRPortfolioManager/2.0)"},
                )
                if response.status_code == 200:
                    feed_items = _parse_feed(response.content, source_name, remaining)
                    if feed_items:
                        news_items.extend(feed_items)
                        remaining = max(0, limit - len(news_items))
                        if remaining == 0:
                            break
            except Exception as exc:
                logger.warning("Error fetching news from %s: %s", source_name, exc)
                continue

    if not news_items:
        logger.error("All news sources failed, using fallback news")
        news_items = [
            {
                "title": "Swiss Markets Summary",
                "summary": "Live RSS feeds are currently unavailable. Refresh later for the latest market headlines.",
                "link": "#",
                "published": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "source": "Market Summary",
            }
        ]
    else:
        with _CACHE_LOCK:
            _NEWS_CACHE["timestamp"] = now
            _NEWS_CACHE["items"] = list(news_items)

    return news_items[:limit]
