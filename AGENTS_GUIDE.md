# Agent Development Guide

This guide provides step-by-step instructions for adding new agents to the Multi-Agent Backend Service.

## 📋 Agent Structure Overview

Each agent is a self-contained module with:
- **Models**: Request/response data structures (Pydantic)
- **Service**: Business logic and external integrations
- **Router**: FastAPI endpoints

## 🎯 Step-by-Step Agent Creation

### Step 1: Create Agent Directory

```bash
mkdir -p agents/my_agent
touch agents/my_agent/__init__.py
touch agents/my_agent/models.py
touch agents/my_agent/service.py
touch agents/my_agent/router.py
```

### Step 2: Define Models (`models.py`)

```python
"""
Pydantic models for My Agent requests and responses.
"""
from pydantic import BaseModel, Field
from typing import Optional, List


class MyAgentRequest(BaseModel):
    """Request model for My Agent."""
    input_text: str = Field(..., description="Input text to process")
    options: Optional[dict] = Field(default=None, description="Additional options")


class MyAgentResponse(BaseModel):
    """Response model for My Agent."""
    result: str = Field(..., description="Processing result")
    success: bool = Field(..., description="Whether processing was successful")
    metadata: Optional[dict] = Field(default=None, description="Additional metadata")
    error: Optional[str] = Field(default=None, description="Error message if failed")


class AgentHealthResponse(BaseModel):
    """Health check response."""
    agent: str = Field(..., description="Agent name")
    status: str = Field(..., description="Agent status")
    capabilities: List[str] = Field(..., description="Agent capabilities")
```

### Step 3: Implement Service (`service.py`)

```python
"""
Service layer for My Agent.
Handles the business logic.
"""
import logging
from .models import MyAgentRequest, MyAgentResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MyAgentService:
    """Service class for My Agent."""
    
    def __init__(self):
        """Initialize the agent service."""
        # Initialize any clients, connections, or resources
        pass
    
    async def process(self, request: MyAgentRequest) -> MyAgentResponse:
        """
        Process the request.
        
        Args:
            request: MyAgentRequest containing input data
            
        Returns:
            MyAgentResponse with processing results
        """
        try:
            logger.info(f"Processing request: {request.input_text}")
            
            # TODO: Implement your logic here
            result = f"Processed: {request.input_text}"
            
            return MyAgentResponse(
                result=result,
                success=True,
                metadata={"processed_length": len(request.input_text)}
            )
            
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            return MyAgentResponse(
                result="",
                success=False,
                error=str(e)
            )


# Create singleton instance
my_agent_service = MyAgentService()
```

### Step 4: Create Router (`router.py`)

```python
"""
API router for My Agent endpoints.
"""
from fastapi import APIRouter, HTTPException, status
from .models import MyAgentRequest, MyAgentResponse, AgentHealthResponse
from .service import my_agent_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/my_agent",
    response_model=MyAgentResponse,
    summary="Process with My Agent",
    description="Process input with My Agent"
)
async def process_request(request: MyAgentRequest) -> MyAgentResponse:
    """
    Process a request with My Agent.
    
    Args:
        request: MyAgentRequest with input data
        
    Returns:
        MyAgentResponse with processing results
        
    Raises:
        HTTPException: If processing fails
    """
    try:
        logger.info(f"Received request for My Agent")
        response = await my_agent_service.process(request)
        return response
    except Exception as e:
        logger.error(f"Error in My Agent endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process request: {str(e)}"
        )


@router.get(
    "/my_agent/health",
    response_model=AgentHealthResponse,
    summary="My Agent health check",
    description="Returns the health status and capabilities of My Agent"
)
async def health_check() -> AgentHealthResponse:
    """
    Health check endpoint for My Agent.
    
    Returns:
        AgentHealthResponse with agent status and capabilities
    """
    return AgentHealthResponse(
        agent="my_agent",
        status="healthy",
        capabilities=[
            "Process text input",
            "Return processed results",
            "Handle errors gracefully"
        ]
    )
```

### Step 5: Register in Main Application

Edit `main.py`:

```python
# Add import at the top
from agents.my_agent.router import router as my_agent_router

# Register the router (add after existing routers)
app.include_router(my_agent_router, prefix="/api", tags=["My Agent"])

# Update the root endpoint to include your agent
@app.get("/")
async def root():
    return {
        "service": "Multi-Agent Backend Service",
        "version": "1.0.0",
        "agents": [
            {
                "name": "playwright_agent",
                "endpoint": "/api/playwright_agent",
                "description": "Accepts links and parses documents/PDFs"
            },
            {
                "name": "my_agent",
                "endpoint": "/api/my_agent",
                "description": "Process text input with My Agent"
            }
        ]
    }
```

### Step 6: Add Tests

Create `tests/test_my_agent.py`:

```python
"""
Tests for My Agent.
"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_my_agent_health():
    """Test My Agent health check."""
    response = client.get("/api/my_agent/health")
    assert response.status_code == 200
    data = response.json()
    assert data["agent"] == "my_agent"
    assert data["status"] == "healthy"


def test_my_agent_process():
    """Test My Agent processing."""
    response = client.post(
        "/api/my_agent",
        json={
            "input_text": "test input",
            "options": {}
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    assert "success" in data
```

## 🔧 Common Patterns

### Pattern 1: External API Integration

```python
# In service.py
import httpx

class MyAgentService:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def process(self, request: MyAgentRequest):
        response = await self.client.post(
            "https://api.example.com/process",
            json={"data": request.input_text}
        )
        return MyAgentResponse(
            result=response.json()["result"],
            success=True
        )
```

### Pattern 2: Database Integration

```python
# In service.py
from sqlalchemy.ext.asyncio import AsyncSession

class MyAgentService:
    async def process(self, request: MyAgentRequest, db: AsyncSession):
        # Query database
        result = await db.execute(select(Model).where(...))
        return MyAgentResponse(result=result, success=True)
```

### Pattern 3: File Processing

```python
# In service.py
import aiofiles

class MyAgentService:
    async def process_file(self, file_path: str):
        async with aiofiles.open(file_path, mode='r') as f:
            content = await f.read()
            # Process content
        return MyAgentResponse(result=content, success=True)
```

### Pattern 4: Async Task Processing

```python
# In service.py
import asyncio

class MyAgentService:
    async def process(self, request: MyAgentRequest):
        # Process multiple tasks concurrently
        tasks = [
            self._process_item(item)
            for item in request.items
        ]
        results = await asyncio.gather(*tasks)
        return MyAgentResponse(result=results, success=True)
    
    async def _process_item(self, item):
        # Process individual item
        pass
```

## 📝 Best Practices

### 1. Error Handling

Always handle exceptions gracefully:

```python
try:
    result = await some_operation()
    return MyAgentResponse(result=result, success=True)
except SpecificException as e:
    logger.error(f"Specific error: {e}")
    return MyAgentResponse(result="", success=False, error=str(e))
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    return MyAgentResponse(result="", success=False, error="Internal error")
```

### 2. Logging

Use structured logging:

```python
logger.info(f"Processing request", extra={
    "request_id": request.id,
    "user": request.user
})
```

### 3. Validation

Use Pydantic validators:

```python
from pydantic import validator

class MyAgentRequest(BaseModel):
    input_text: str
    
    @validator('input_text')
    def validate_input(cls, v):
        if len(v) > 1000:
            raise ValueError('Input too long')
        return v
```

### 4. Configuration

Use the centralized config:

```python
from config import settings

class MyAgentService:
    def __init__(self):
        self.timeout = settings.REQUEST_TIMEOUT
```

### 5. Documentation

Add comprehensive docstrings:

```python
async def process(self, request: MyAgentRequest) -> MyAgentResponse:
    """
    Process the request with detailed logic.
    
    Args:
        request: MyAgentRequest containing:
            - input_text: Text to process
            - options: Optional processing parameters
    
    Returns:
        MyAgentResponse containing:
            - result: Processed output
            - success: Processing status
            - metadata: Additional information
    
    Raises:
        ValueError: If input validation fails
        ConnectionError: If external service is unavailable
    """
```

## 🧪 Testing Your Agent

```bash
# Install dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/test_my_agent.py -v

# Run with coverage
pytest --cov=agents/my_agent tests/test_my_agent.py
```

## 🚀 Deployment Checklist

- [ ] All endpoints tested
- [ ] Health check implemented
- [ ] Error handling complete
- [ ] Logging configured
- [ ] Documentation updated
- [ ] README updated with new agent info
- [ ] Environment variables documented
- [ ] Dependencies added to requirements.txt

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Async Python](https://docs.python.org/3/library/asyncio.html)

## 💡 Tips

1. **Keep it simple**: Start with basic functionality, then iterate
2. **Reuse code**: Create common utilities in a `utils/` directory
3. **Monitor performance**: Add timing logs for slow operations
4. **Handle timeouts**: Always set timeouts for external calls
5. **Version your API**: Consider versioning if breaking changes are expected

## 🤝 Need Help?

Refer to the existing `playwright_agent` as a complete reference implementation.
