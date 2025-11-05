"""Pydantic models for Scraper agent requests and responses."""
from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional


class PDFLinkRequest(BaseModel):
    """Request model for extracting PDF links via scraper agent."""
    url: HttpUrl = Field(..., description="URL to extract PDF links from")
    depth: int = Field(1, ge=0, le=5, description="Crawl depth (0 = only given page)")
    max_pages: int = Field(50, ge=1, le=1000, description="Maximum pages to fetch per site")
    timeout: int = Field(10, ge=1, le=60, description="Request timeout in seconds")


class PDFLinkResponse(BaseModel):
    """Response model for PDF link extraction."""
    url: str = Field(..., description="The URL that was scanned")
    success: bool = Field(..., description="Whether the extraction was successful")
    pdf_links: List[str] = Field(
        default_factory=list,
        description="List of unique PDF URLs found on the site"
    )
    total_pdfs: int = Field(..., description="Total number of PDFs found")
    error: Optional[str] = Field(None, description="Error message if extraction failed")


class AgentHealthResponse(BaseModel):
    """Health check response for the agent."""
    agent: str = Field(..., description="Agent name")
    status: str = Field(..., description="Agent status")
    capabilities: List[str] = Field(..., description="Agent capabilities")
