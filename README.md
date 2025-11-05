# Multi-Agent Backend Service

A scalable FastAPI-based backend service with multiple specialized agents. Each agent is accessible through dedicated API endpoints following the pattern `/api/{agent_name}`.

## 🏗️ Architecture

```
Python-Backend-Service/
├── main.py                 # FastAPI application entry point
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── .env.example          # Environment variables template
├── .gitignore            # Git ignore rules
└── agents/               # Agents directory
    ├── __init__.py
    └── playwright_agent/ # Playwright agent for parsing links
        ├── __init__.py
        ├── router.py     # API routes
        ├── service.py    # Business logic
        └── models.py     # Pydantic models
```

## 🤖 Available Agents

### 1. Playwright Agent (`/api/playwright_agent`)

Accepts URLs and parses them for documents and PDFs using Playwright.

**Capabilities:**
- Parse web pages for document links
- Extract PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT files
- Handle redirects
- Extract embedded iframes
- Support for multiple document types filtering

**Endpoint:** `POST /api/playwright_agent`

**Request Example:**
```json
{
  "url": "https://example.com",
  "include_types": ["pdf", "docx"],
  "follow_redirects": true,
  "max_depth": 1
}
```

**Response Example:**
```json
{
  "url": "https://example.com",
  "success": true,
  "documents": [
    {
      "url": "https://example.com/document.pdf",
      "type": "pdf",
      "filename": "document.pdf",
      "size": null,
      "link_text": "Download PDF"
    }
  ],
  "total_documents": 1,
  "error": null,
  "metadata": {
    "title": "Example Page",
    "final_url": "https://example.com"
  }
}
```

**Health Check:** `GET /api/playwright_agent/health`

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- pip
- Virtual environment (recommended)

### Installation

1. **Clone the repository** (if not already done):
```bash
cd /Users/priyamsekra/my_code/DATA\ 2/EY\ Tech\ 26/Python-Backend-Service
```

2. **Create and activate virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Install Playwright browsers**:
```bash
playwright install chromium
```

5. **Set up environment variables**:
```bash
cp .env.example .env
# Edit .env with your settings if needed
```

6. **Run the application**:
```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Using Uvicorn directly

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 📚 API Documentation

Once the server is running, access the interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## 🔧 Configuration

Edit the `.env` file or set environment variables:

```env
# Server Settings
HOST=0.0.0.0
PORT=8000

# Playwright Settings
PLAYWRIGHT_TIMEOUT=30000      # Timeout in milliseconds
PLAYWRIGHT_HEADLESS=true      # Run browser in headless mode

# Request Settings
MAX_RETRIES=3
REQUEST_TIMEOUT=30
```

## 🎯 Adding New Agents

To add a new agent to the system, follow these steps:

### 1. Create Agent Directory Structure

```bash
mkdir -p agents/new_agent_name
touch agents/new_agent_name/__init__.py
touch agents/new_agent_name/models.py
touch agents/new_agent_name/service.py
touch agents/new_agent_name/router.py
```

### 2. Define Models (`models.py`)

```python
from pydantic import BaseModel, Field

class NewAgentRequest(BaseModel):
    """Request model for your agent."""
    input_data: str = Field(..., description="Input description")

class NewAgentResponse(BaseModel):
    """Response model for your agent."""
    result: str = Field(..., description="Result description")
    success: bool
```

### 3. Implement Service (`service.py`)

```python
from .models import NewAgentRequest, NewAgentResponse

class NewAgentService:
    """Service class for your agent logic."""
    
    async def process(self, request: NewAgentRequest) -> NewAgentResponse:
        # Implement your logic here
        return NewAgentResponse(
            result="processed data",
            success=True
        )

# Create singleton
new_agent_service = NewAgentService()
```

### 4. Create Router (`router.py`)

```python
from fastapi import APIRouter
from .models import NewAgentRequest, NewAgentResponse
from .service import new_agent_service

router = APIRouter()

@router.post("/new_agent_name", response_model=NewAgentResponse)
async def process_request(request: NewAgentRequest) -> NewAgentResponse:
    """Process request with new agent."""
    return await new_agent_service.process(request)

@router.get("/new_agent_name/health")
async def health_check():
    """Health check endpoint."""
    return {"agent": "new_agent_name", "status": "healthy"}
```

### 5. Register Router in `main.py`

```python
from agents.new_agent_name.router import router as new_agent_router

# Add to main.py
app.include_router(new_agent_router, prefix="/api", tags=["New Agent"])
```

### 6. Update Root Endpoint

Add your agent info to the agents list in the root endpoint in `main.py`.

## 🧪 Testing

### Manual Testing with curl

```bash
# Test Playwright Agent
curl -X POST "http://localhost:8000/api/playwright_agent" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com",
    "include_types": ["pdf"],
    "follow_redirects": true,
    "max_depth": 1
  }'

# Health check
curl http://localhost:8000/api/playwright_agent/health
```

### Automated Testing

Run tests with pytest (after implementing test files):
```bash
pytest tests/ -v
```

## 📝 Project Structure Details

### `main.py`
- FastAPI application initialization
- CORS middleware configuration
- Router registration
- Root and health check endpoints

### `config.py`
- Centralized configuration using Pydantic Settings
- Environment variable management
- Default values for all settings

### `agents/`
Each agent follows a consistent structure:
- **`models.py`**: Request/response Pydantic models
- **`service.py`**: Business logic and external integrations
- **`router.py`**: FastAPI route handlers
- **`__init__.py`**: Package initialization

## 🔒 Security Considerations

- Use environment variables for sensitive data
- Implement rate limiting for production
- Add authentication/authorization as needed
- Validate and sanitize all inputs
- Use HTTPS in production

## 📊 Monitoring and Logging

Logs are configured in each agent's service file. Monitor:
- Request/response patterns
- Error rates
- Performance metrics
- Resource usage

## 🚢 Deployment

### Docker (Recommended)

Create a `Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium
RUN playwright install-deps chromium

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:
```bash
docker build -t multi-agent-backend .
docker run -p 8000:8000 multi-agent-backend
```

## 🤝 Contributing

When adding new features:
1. Follow the existing agent structure
2. Add comprehensive docstrings
3. Update this README
4. Test thoroughly
5. Update API documentation

## 📄 License

[Add your license here]

## 📧 Contact

[Add contact information]
