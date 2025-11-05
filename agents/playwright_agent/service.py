"""Service layer for Playwright agent.
Handles the business logic for extracting PDF links from webpages."""
from typing import List, Set
from urllib.parse import urljoin
from playwright.async_api import async_playwright
from playwright._impl._errors import TimeoutError as PlaywrightTimeoutError
from .models import PDFLinkRequest, PDFLinkResponse
from config import settings
from logging_config import get_logger

logger = get_logger(__name__)


class PlaywrightAgentService:
    """Service class for Playwright-based PDF link extraction."""
    
    @staticmethod
    def _is_pdf_link(url: str) -> bool:
        """Check if URL points to a PDF."""
        return '.pdf' in url.lower()
    
    async def _extract_pdf_links(self, page, base_url: str) -> List[str]:
        """Extract PDF links from a page."""
        pdf_links = []
        seen_urls: Set[str] = set()
        
        try:
            # Get all links from the page
            links = await page.query_selector_all('a[href]')
            
            for link in links:
                try:
                    href = await link.get_attribute('href')
                    if not href:
                        continue
                    
                    # Convert relative URLs to absolute
                    absolute_url = urljoin(base_url, href)
                    
                    # Check if it's a PDF link and not already seen
                    if self._is_pdf_link(absolute_url) and absolute_url not in seen_urls:
                        pdf_links.append(absolute_url)
                        seen_urls.add(absolute_url)
                        logger.debug(f"PDF link found: {absolute_url}")
                        
                except Exception as e:
                    logger.warning(f"Error processing link: {str(e)}")
                    continue
            
            # Also check for embedded iframes with PDFs
            iframes = await page.query_selector_all('iframe[src]')
            for iframe in iframes:
                try:
                    src = await iframe.get_attribute('src')
                    if src and self._is_pdf_link(src):
                        absolute_url = urljoin(base_url, src)
                        if absolute_url not in seen_urls:
                            pdf_links.append(absolute_url)
                            seen_urls.add(absolute_url)
                            logger.debug(f"PDF found in iframe: {absolute_url}")
                except Exception as e:
                    logger.warning(f"Error processing iframe: {str(e)}")
                    continue
            
        except Exception as e:
            logger.error(f"Error extracting PDFs from page: {str(e)}", exc_info=True)
            raise
        
        return pdf_links
    
    async def extract_pdf_links(self, request: PDFLinkRequest) -> PDFLinkResponse:
        """
        Extract PDF links from a URL.
        
        Args:
            request: PDFLinkRequest containing the URL to scan
            
        Returns:
            PDFLinkResponse with discovered PDF links
        """
        url = str(request.url)
        logger.info(f"Extracting PDF links from: {url}")
        
        try:
            async with async_playwright() as p:
                # Launch browser
                browser = await p.chromium.launch(
                    headless=settings.PLAYWRIGHT_HEADLESS,
                    timeout=settings.PLAYWRIGHT_TIMEOUT
                )
                
                try:
                    # Create browser context
                    context = await browser.new_context(
                        viewport={'width': 1920, 'height': 1080}
                    )
                    
                    # Create page
                    page = await context.new_page()
                    
                    # Navigate to URL
                    logger.debug(f"Navigating to {url}")
                    await page.goto(
                        url,
                        wait_until="networkidle",
                        timeout=settings.PLAYWRIGHT_TIMEOUT
                    )
                    
                    # Extract PDF links
                    pdf_links = await self._extract_pdf_links(page, url)
                    
                    logger.info(f"Found {len(pdf_links)} PDF links on {url}")
                    
                    return PDFLinkResponse(
                        url=url,
                        success=True,
                        pdf_links=pdf_links,
                        total_pdfs=len(pdf_links)
                    )
                    
                finally:
                    await browser.close()
                    
        except PlaywrightTimeoutError:
            error_msg = f"Timeout while loading {url}"
            logger.error(error_msg)
            return PDFLinkResponse(
                url=url,
                success=False,
                pdf_links=[],
                total_pdfs=0,
                error=error_msg
            )
            
        except Exception as e:
            error_msg = f"Error extracting PDFs from {url}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return PDFLinkResponse(
                url=url,
                success=False,
                pdf_links=[],
                total_pdfs=0,
                error=error_msg
            )


# Create singleton instance
playwright_service = PlaywrightAgentService()
