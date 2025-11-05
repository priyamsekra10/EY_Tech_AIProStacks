#!/usr/bin/env python3
"""
Find PDF links from given websites.

Usage:
  python find_pdfs.py https://example.com https://domain.com/page \
      --crawl --max-depth 2 --max-pages 200 --out csv --outfile pdf_links.csv

Defaults:
  - Without --crawl: only scans the provided page(s).
  - With    --crawl: BFS crawl within the same registrable domain (depth-limited).
"""

import argparse
import csv
import json
import re
import sys
import time
from collections import deque, defaultdict
from urllib.parse import urljoin, urlparse, urldefrag

import requests
from bs4 import BeautifulSoup
from urllib import robotparser

PDF_RE = re.compile(r"\.pdf(\?.*)?$", re.IGNORECASE)

DEFAULT_HEADERS = {
    "User-Agent": "PDFLinkFinder/1.0 (+https://github.com/your-org/pdf-finder)"
}
REQUEST_TIMEOUT = 12  # seconds


def normalize_url(base_url: str, href: str) -> str | None:
    if not href:
        return None
    # Resolve relative paths; drop in-page fragments
    abs_url = urldefrag(urljoin(base_url, href)).url
    # Drop non-http(s)
    p = urlparse(abs_url)
    if p.scheme not in ("http", "https"):
        return None
    return abs_url


def same_registrable_domain(url_a: str, url_b: str) -> bool:
    """
    Consider two URLs 'same domain' if their netlocs share the same registrable domain.
    This is a simple heuristic using the last two labels (e.g., example.com).
    For stricter correctness, use publicsuffixlist, but we avoid extra deps here.
    """
    def last_two(host: str) -> str:
        parts = host.split(".")
        return ".".join(parts[-2:]) if len(parts) >= 2 else host

    a = urlparse(url_a).hostname or ""
    b = urlparse(url_b).hostname or ""
    return last_two(a.lower()) == last_two(b.lower())


def get_robot_parser(start_url: str) -> robotparser.RobotFileParser:
    robots_url = urljoin(start_url, "/robots.txt")
    rp = robotparser.RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
    except Exception:
        # If robots fetch fails, be conservative and allow
        rp = robotparser.RobotFileParser()
        rp.parse("User-agent: *\nAllow: /".splitlines())
    return rp


def fetch(url: str, session: requests.Session) -> requests.Response | None:
    try:
        resp = session.get(url, headers=DEFAULT_HEADERS, timeout=REQUEST_TIMEOUT)
        # Follow only successful HTML responses in crawl
        return resp
    except requests.RequestException:
        return None


def extract_links_and_pdfs(page_url: str, html: str) -> tuple[set[str], set[str]]:
    soup = BeautifulSoup(html, "html.parser")
    links = set()
    pdfs = set()

    for tag in soup.find_all("a", href=True):
        abs_url = normalize_url(page_url, tag.get("href"))
        if not abs_url:
            continue
        if PDF_RE.search(abs_url):
            pdfs.add(abs_url)
        else:
            links.add(abs_url)

    # Also look at <embed> and <iframe> sources that might point to PDFs
    for tag in soup.find_all(["embed", "iframe"], src=True):
        abs_url = normalize_url(page_url, tag.get("src"))
        if abs_url and PDF_RE.search(abs_url):
            pdfs.add(abs_url)

    return links, pdfs


def scan_pages(start_urls: list[str],
               crawl: bool,
               max_depth: int,
               max_pages: int) -> dict[str, set[str]]:
    """
    Returns: dict from site_root (scheme://host) -> set of pdf URLs
    """
    session = requests.Session()
    results = defaultdict(set)

    for root in start_urls:
        # Normalize root
        root = normalize_url(root, "")
        if not root:
            continue

        root_parsed = urlparse(root)
        site_root = f"{root_parsed.scheme}://{root_parsed.netloc}"

        # robots
        rp = get_robot_parser(site_root)

        # BFS state
        queue = deque([(root, 0)])
        visited = set()
        pages_seen = 0

        while queue:
            url, depth = queue.popleft()
            if url in visited:
                continue
            visited.add(url)

            # Obey robots.txt (for the crawling/scanning step)
            if not rp.can_fetch(DEFAULT_HEADERS["User-Agent"], url):
                continue

            resp = fetch(url, session)
            if not resp:
                continue

            content_type = (resp.headers.get("Content-Type") or "").lower()
            # If this page is itself a PDF, count it directly
            if "application/pdf" in content_type or PDF_RE.search(url):
                results[site_root].add(url)
                continue

            if "text/html" not in content_type:
                continue

            pages_seen += 1
            links, pdfs = extract_links_and_pdfs(url, resp.text)
            for p in pdfs:
                results[site_root].add(p)

            # If not crawling, stop after the provided pages
            if not crawl:
                continue

            # Enqueue in-domain links if depth allows
            if depth < max_depth and pages_seen < max_pages:
                for nxt in links:
                    if same_registrable_domain(root, nxt) and nxt not in visited:
                        queue.append((nxt, depth + 1))

            if pages_seen >= max_pages:
                break  # stop early

            # be polite-ish
            time.sleep(0.1)

    return results


def write_out(results: dict[str, set[str]], out_fmt: str, outfile: str | None):
    if out_fmt == "plain":
        for site, pdfs in results.items():
            print(f"# {site}")
            for p in sorted(pdfs):
                print(p)
            print()
        return

    if out_fmt == "csv":
        rows = []
        for site, pdfs in results.items():
            for p in sorted(pdfs):
                rows.append({"site": site, "pdf_url": p})
        if outfile:
            with open(outfile, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["site", "pdf_url"])
                writer.writeheader()
                writer.writerows(rows)
            print(f"Saved CSV to {outfile}")
        else:
            writer = csv.DictWriter(sys.stdout, fieldnames=["site", "pdf_url"])
            writer.writeheader()
            writer.writerows(rows)
        return

    if out_fmt == "json":
        data = {site: sorted(list(pdfs)) for site, pdfs in results.items()}
        if outfile:
            with open(outfile, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(f"Saved JSON to {outfile}")
        else:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        return


def main():
    parser = argparse.ArgumentParser(description="Find PDF links on websites.")
    parser.add_argument("urls", nargs="+", help="Start URLs (one or more)")
    parser.add_argument("--crawl", action="store_true",
                        help="Crawl within the same registrable domain (BFS)")
    parser.add_argument("--max-depth", type=int, default=1,
                        help="Max crawl depth (default: 1)")
    parser.add_argument("--max-pages", type=int, default=150,
                        help="Max pages to visit per site (default: 150)")
    parser.add_argument("--out", choices=["plain", "csv", "json"], default="plain",
                        help="Output format (default: plain)")
    parser.add_argument("--outfile", type=str, default=None,
                        help="Path to save CSV/JSON output")
    args = parser.parse_args()

    results = scan_pages(args.urls, args.crawl, args.max_depth, args.max_pages)
    write_out(results, args.out, args.outfile)


if __name__ == "__main__":
    main()