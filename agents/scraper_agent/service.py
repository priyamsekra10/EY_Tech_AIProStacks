"""Service layer for Scraper agent.
Extracts PDF links from websites using Python standard library only.
"""
import ssl
import socket
import asyncio
from collections import deque
from html.parser import HTMLParser
from typing import Set, Tuple
from urllib.parse import urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

from .models import PDFLinkRequest, PDFLinkResponse
from logging_config import get_logger

logger = get_logger(__name__)


class _LinkExtractor(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__()
        self.base_url = base_url
        self.links: Set[str] = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("a", "area", "link"):
            v = a.get("href")
            if v:
                self._add(v)
        elif tag in ("iframe", "embed", "object", "source"):
            v = a.get("src") or a.get("data")
            if v:
                self._add(v)

    def _add(self, href: str):
        href = href.strip()
        if not href or href.startswith(("javascript:", "mailto:", "#")):
            return
        self.links.add(urljoin(self.base_url, href))


def _is_pdf(u: str) -> bool:
    p = urlparse(u)
    path = p.path.lower()
    return ".pdf" in path


def _fetch(url: str, timeout: int) -> Tuple[str, str]:
    req = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; ScraperAgent/1.0)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    ctx = ssl.create_default_context()
    with urlopen(req, timeout=timeout, context=ctx) as resp:
        final_url = resp.geturl()
        ctype = resp.headers.get("Content-Type", "")
        if "text/html" not in ctype and "application/xhtml+xml" not in ctype:
            return "", final_url
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="ignore"), final_url


def _extract_links(html: str, base_url: str) -> Set[str]:
    p = _LinkExtractor(base_url)
    p.feed(html)
    return p.links


def _host(u: str) -> str:
    h = urlparse(u).netloc.lower()
    if h.startswith("www."):
        h = h[4:]
    return h


def _normalize(u: str) -> str:
    u = u.strip()
    if not u:
        return u
    if "://" not in u:
        u = "https://" + u
    return u


def _find_pdf_links_sync(seed_url: str, depth: int, max_pages: int, timeout: int) -> Set[str]:
    seed_url = _normalize(seed_url)
    start_host = _host(seed_url)
    visited: Set[str] = set()
    pdfs: Set[str] = set()
    q: deque[Tuple[str, int]] = deque([(seed_url, 0)])
    while q and len(visited) < max_pages:
        url, d = q.popleft()
        if url in visited:
            continue
        visited.add(url)
        try:
            html, final_url = _fetch(url, timeout)
        except (URLError, HTTPError, ssl.SSLError, socket.timeout):
            continue
        if not html:
            continue
        base = final_url or url
        for link in _extract_links(html, base):
            if _is_pdf(link):
                pdfs.add(link)
            elif d < depth and _host(link) == start_host:
                if link not in visited:
                    q.append((link, d + 1))
    return pdfs


class ScraperAgentService:
    """Service class for standard-library-based PDF link extraction."""

    async def extract_pdf_links(self, request: PDFLinkRequest) -> PDFLinkResponse:
        url = str(request.url)
        depth = request.depth
        max_pages = request.max_pages
        timeout = request.timeout
        logger.info(f"Extracting PDF links (scraper) from: {url} depth={depth} max_pages={max_pages}")
        try:
            pdfs: Set[str] = await asyncio.to_thread(
                _find_pdf_links_sync, url, depth, max_pages, timeout
            )
            unique_sorted = sorted(pdfs)
            logger.info(f"Found {len(unique_sorted)} PDF links on {url}")
            return PDFLinkResponse(
                url=url,
                success=True,
                pdf_links=unique_sorted,
                total_pdfs=len(unique_sorted),
            )
        except Exception as e:
            logger.error(f"Error extracting PDFs from {url}: {e}", exc_info=True)
            return PDFLinkResponse(
                url=url,
                success=False,
                pdf_links=[],
                total_pdfs=0,
                error=str(e),
            )


# Create singleton instance
scraper_service = ScraperAgentService()
