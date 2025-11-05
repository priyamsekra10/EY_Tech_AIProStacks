"""
Example usage script for the Multi-Agent Backend Service.
This script demonstrates how to interact with the API.
"""
import httpx
import asyncio
import json
from typing import Dict, Any


BASE_URL = "http://localhost:8000"


async def test_service_info():
    """Test the root endpoint to get service information."""
    print("=" * 60)
    print("Testing Service Info Endpoint")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/")
        print(f"Status: {response.status_code}")
        print(f"Response:\n{json.dumps(response.json(), indent=2)}")
        print()


async def test_health_check():
    """Test the health check endpoint."""
    print("=" * 60)
    print("Testing Health Check Endpoint")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response:\n{json.dumps(response.json(), indent=2)}")
        print()


async def test_scraper_agent_health():
    """Test the Scraper agent health check."""
    print("=" * 60)
    print("Testing Playwright Agent Health")
    print("=" * 60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/api/scraper_agent/health")
        print(f"Status: {response.status_code}")
        print(f"Response:\n{json.dumps(response.json(), indent=2)}")
        print()


async def test_scraper_agent_parse(url: str = "https://example.com"):
    """
    Test the Playwright agent link parsing.
    
    Args:
        url: URL to parse for documents
    """
    print("=" * 60)
    print(f"Testing Scraper Agent - Parsing URL: {url}")
    print("=" * 60)
    
    request_data = {
        "url": url,
        "depth": 1,
        "max_pages": 50,
        "timeout": 10
    }
    
    print(f"Request Data:\n{json.dumps(request_data, indent=2)}")
    print()
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        try:
            response = await client.post(
                f"{BASE_URL}/api/scraper_agent",
                json=request_data
            )
            print(f"Status: {response.status_code}")
            print(f"Response:\n{json.dumps(response.json(), indent=2)}")
            print()
            
            # Display results summary
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    print(f"✓ Successfully parsed {data.get('url')}")
                    print(f"✓ Found {data.get('total_pdfs')} PDFs")
                    if data.get("pdf_links"):
                        print("\nDiscovered PDF links:")
                        for i, link in enumerate(data["pdf_links"], 1):
                            print(f"  {i}. {link}")
                else:
                    print(f"✗ Parsing failed: {data.get('error')}")
            else:
                print(f"✗ Request failed with status {response.status_code}")
                
        except Exception as e:
            print(f"✗ Error: {e}")
        
        print()


async def main():
    """Run all example tests."""
    print("\n" + "=" * 60)
    print("Multi-Agent Backend Service - Example Usage")
    print("=" * 60 + "\n")
    
    try:
        # Test basic endpoints
        await test_service_info()
        await test_health_check()
        await test_scraper_agent_health()
        
        # Test Scraper agent with example URL
        # You can change this to any URL you want to test
        await test_scraper_agent_parse("https://example.com")
        
        # Example: Parse a page that might have documents
        # Uncomment and modify as needed:
        # await test_scraper_agent_parse("https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/")
        
    except httpx.ConnectError:
        print("✗ Error: Could not connect to the server.")
        print("  Make sure the server is running on http://localhost:8000")
        print("  Start the server with: python main.py")
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
    
    print("=" * 60)
    print("Tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
