"""
API router for Scraper agent endpoints.
"""
from fastapi import APIRouter, HTTPException, status
from .models import PDFLinkRequest, PDFLinkResponse, AgentHealthResponse
from .service import scraper_service
from logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post(
    "/scraper_agent",
    response_model=PDFLinkResponse,
    summary="Extract PDF links from a website",
    description="Accepts a URL and extracts unique PDF links found on the site within crawl depth"
)
async def extract_pdfs(request: PDFLinkRequest) -> PDFLinkResponse:
    return await extract_pdf_links(request)


@router.post(
    "/scraper_agent/extract-pdfs",
    response_model=PDFLinkResponse,
    summary="Extract PDF links from a website",
    description="Accepts a URL and extracts unique PDF links found on the site within crawl depth"
)
async def extract_pdf_links(request: PDFLinkRequest) -> PDFLinkResponse:
    try:
        logger.info(f"Received request to extract PDFs (scraper) from: {str(request.url)}")
        response = await scraper_service.extract_pdf_links(request)
        logger.info(
            f"Extraction complete for {str(request.url)}: "
            f"Found {response.total_pdfs} PDFs"
        )
        return response
    except Exception as e:
        logger.error(
            f"Error in extract_pdf_links endpoint for {str(request.url)}: {str(e)}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to extract PDF links: {str(e)}"
        )


@router.get(
    "/scraper_agent/health",
    response_model=AgentHealthResponse,
    summary="Scraper agent health check",
    description="Returns the health status and capabilities of the Scraper agent"
)
async def health_check() -> AgentHealthResponse:
    logger.debug("Scraper agent health check requested")
    return AgentHealthResponse(
        agent="scraper_agent",
        status="healthy",
        capabilities=[
            "Extract PDF links from websites",
            "Convert relative URLs to absolute URLs",
            "Crawl within domain with depth and page limits"
        ]
    )
