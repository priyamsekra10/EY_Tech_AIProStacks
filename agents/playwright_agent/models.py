"""Pydantic models for Playwright agent requests and responses."""
from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional


class PDFLinkRequest(BaseModel):
    """Request model for extracting PDF links."""
    url: HttpUrl = Field(..., description="URL to extract PDF links from")


class PDFLinkResponse(BaseModel):
    """Response model for PDF link extraction."""
    url: str = Field(..., description="The URL that was scanned")
    success: bool = Field(..., description="Whether the extraction was successful")
    pdf_links: List[str] = Field(
        default_factory=list,
        description="List of PDF URLs found on the page"
    )
    total_pdfs: int = Field(..., description="Total number of PDFs found")
    error: Optional[str] = Field(None, description="Error message if extraction failed")


class AgentHealthResponse(BaseModel):
    """Health check response for the agent."""
    agent: str = Field(..., description="Agent name")
    status: str = Field(..., description="Agent status")
    capabilities: List[str] = Field(..., description="Agent capabilities")
