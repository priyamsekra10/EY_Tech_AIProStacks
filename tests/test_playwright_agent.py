"""
Tests for Playwright Agent.
"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_playwright_agent_health():
    """Test Playwright agent health check endpoint."""
    response = client.get("/api/playwright_agent/health")
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "playwright_agent"
    assert data["status"] == "healthy"
    assert "capabilities" in data
    assert len(data["capabilities"]) > 0


def test_playwright_agent_parse_links_invalid_url():
    """Test Playwright agent with invalid URL."""
    response = client.post(
        "/api/playwright_agent",
        json={
            "url": "not-a-valid-url",
            "follow_redirects": True,
            "max_depth": 1
        }
    )
    # Should fail validation
    assert response.status_code == 422


def test_playwright_agent_parse_links_valid_structure():
    """Test Playwright agent request/response structure."""
    # Note: This test might fail if the URL is not accessible
    # or doesn't have the expected structure
    response = client.post(
        "/api/playwright_agent",
        json={
            "url": "https://example.com",
            "follow_redirects": True,
            "max_depth": 1
        }
    )
    
    # Should return 200 even if no documents are found
    assert response.status_code == 200
    data = response.json()
    
    # Check response structure
    assert "url" in data
    assert "success" in data
    assert "documents" in data
    assert "total_documents" in data
    assert isinstance(data["documents"], list)
    assert isinstance(data["total_documents"], int)


def test_root_endpoint():
    """Test root endpoint returns service information."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "service" in data
    assert "agents" in data
    assert len(data["agents"]) > 0


def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


# Example of testing with mocked Playwright
# Uncomment and modify as needed
# @pytest.mark.asyncio
# async def test_playwright_agent_parse_with_mock(mocker):
#     """Test Playwright agent with mocked browser."""
#     from agents.playwright_agent.service import playwright_service
#     
#     mock_response = {
#         "url": "https://example.com",
#         "success": True,
#         "documents": [],
#         "total_documents": 0
#     }
#     
#     mocker.patch.object(
#         playwright_service,
#         'parse_links',
#         return_value=mock_response
#     )
#     
#     response = client.post(
#         "/api/playwright_agent",
#         json={
#             "url": "https://example.com",
#             "follow_redirects": True,
#             "max_depth": 1
#         }
#     )
#     
#     assert response.status_code == 200
#     assert response.json() == mock_response
