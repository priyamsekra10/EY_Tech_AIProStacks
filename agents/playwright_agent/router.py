"""
API router for Playwright agent endpoints.
"""
from fastapi import APIRouter, HTTPException, status
from .models import PDFLinkRequest, PDFLinkResponse, AgentHealthResponse
from .service import playwright_service
from logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter()


@router.post(
    "/playwright_agent",
    response_model=PDFLinkResponse,
    summary="Extract PDF links from a webpage",
    description="Accepts a URL and extracts all PDF links found on that page"
)
async def extract_pdfs(request: PDFLinkRequest) -> PDFLinkResponse:
    """
    Extract PDF links from a webpage.
    
    Args:
        request: PDFLinkRequest with URL to scan
        
    Returns:
        PDFLinkResponse with discovered PDF links
        
    Raises:
        HTTPException: If request validation fails
    """
    return await extract_pdf_links(request)


@router.post(
    "/playwright_agent/extract-pdfs",
    response_model=PDFLinkResponse,
    summary="Extract PDF links from a webpage",
    description="Accepts a URL and extracts all PDF links found on that page"
)
async def extract_pdf_links(request: PDFLinkRequest) -> PDFLinkResponse:
    """
    Extract PDF links from a webpage.
    
    Args:
        request: PDFLinkRequest with URL to scan
        
    Returns:
        PDFLinkResponse with discovered PDF links
        
    Raises:
        HTTPException: If request validation fails
    """
    try:
        logger.info(f"Received request to extract PDFs from: {str(request.url)}")
        
        response = await playwright_service.extract_pdf_links(request)
        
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
    "/playwright_agent/health",
    response_model=AgentHealthResponse,
    summary="Playwright agent health check",
    description="Returns the health status and capabilities of the Playwright agent"
)  
async def health_check() -> AgentHealthResponse:
    """
    Health check endpoint for Playwright agent.
    
    Returns:
        AgentHealthResponse with agent status and capabilities
    """
    logger.debug("Playwright agent health check requested")
    return AgentHealthResponse(
        agent="playwright_agent",
        status="healthy",
        capabilities=[
            "Extract PDF links from webpages",
            "Handle embedded iframes with PDFs",
            "Convert relative URLs to absolute URLs"
        ]
    )
