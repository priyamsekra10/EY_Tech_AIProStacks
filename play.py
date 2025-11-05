import sys
import argparse
import ssl
import socket
from collections import deque
from html.parser import HTMLParser
from typing import Set, Tuple, List
from urllib.parse import urlparse, urljoin
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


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
            "User-Agent": "Mozilla/5.0 (compatible; PDFLinkFinder/1.0)",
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


def find_pdf_links(seed_url: str, depth: int = 1, max_pages: int = 50, timeout: int = 10) -> Set[str]:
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


def _parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Find PDF links on website(s).")
    parser.add_argument("urls", nargs="*", help="Website URLs to scan")
    parser.add_argument("--depth", type=int, default=1, help="Crawl depth (0 = only given page)")
    parser.add_argument("--max-pages", type=int, default=50, help="Maximum pages to fetch per site")
    parser.add_argument("--timeout", type=int, default=10, help="Request timeout in seconds")
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    args = _parse_args(argv)
    urls = args.urls
    if not urls:
        raw = input("Enter one or more website URLs (space-separated): ").strip()
        if not raw:
            print("No URLs provided.")
            return 1
        urls = raw.split()
    for u in urls:
        pdfs = find_pdf_links(u, depth=args.depth, max_pages=args.max_pages, timeout=args.timeout)
        print(f"\nPDF links found on { _normalize(u) } ({len(pdfs)}):")
        for x in sorted(pdfs):
            print(x)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))