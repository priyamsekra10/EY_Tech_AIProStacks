"""
Configuration settings for the application.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # API Settings
    API_VERSION: str = "v1"
    PROJECT_NAME: str = "Multi-Agent Backend Service"
    
    # Server Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # Logging Settings
    LOG_LEVEL: str = "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    JSON_LOGS: bool = False  # Set to True for production JSON logs
    
    # Playwright Settings
    PLAYWRIGHT_TIMEOUT: int = 30000  # 30 seconds
    PLAYWRIGHT_HEADLESS: bool = False  # Set to True for production
    
    # Request Settings
    MAX_RETRIES: int = 3
    REQUEST_TIMEOUT: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Create settings instance
settings = Settings()
