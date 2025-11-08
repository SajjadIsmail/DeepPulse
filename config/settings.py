"""
Configuration management for the Deep Research AI Agent.
Loads environment variables and provides centralized access to app settings.
"""

import os
from typing import Optional
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    google_api_key: str
    tavily_api_key: str
    perplexity_api_key: Optional[str] = None
    
    # Model Configuration
    ai_provider: str = "gemini"  # Options: "gemini", "perplexity"
    gemini_model: str = "gemini-2.5-flash"
    perplexity_model: str = "sonar"
    temperature: float = 0.7
    max_tokens: int = 2048
    
    # Agent Configuration
    max_iterations: int = 5
    search_max_results: int = 10
    
    # Application Configuration
    app_title: str = "Deep Research AI Agent"
    debug_mode: bool = False
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


def load_settings() -> Settings:
    """
    Load settings from environment variables.
    
    Returns:
        Settings: Application settings instance
        
    Raises:
        ValueError: If required environment variables are missing
    """
    # Load .env file
    load_dotenv()
    
    try:
        settings = Settings()
        return settings
    except Exception as e:
        raise ValueError(
            f"Failed to load settings. Please ensure your .env file is properly configured. "
            f"Error: {str(e)}"
        )


def validate_api_keys(settings: Settings) -> bool:
    """
    Validate that all required API keys are present and not placeholder values.
    
    Args:
        settings: Settings instance to validate
        
    Returns:
        bool: True if all API keys are valid
    """
    if not settings.google_api_key or settings.google_api_key == "your_google_api_key_here":
        return False
    
    if not settings.tavily_api_key or settings.tavily_api_key == "your_tavily_api_key_here":
        return False
    
    # Perplexity is optional - only validate if provider is set to perplexity
    if settings.ai_provider == "perplexity":
        if not settings.perplexity_api_key or settings.perplexity_api_key == "your_perplexity_api_key_here":
            return False
    
    return True


# Global settings instance (lazy loaded)
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """
    Get the global settings instance.
    Creates it if it doesn't exist yet.
    
    Returns:
        Settings: The global settings instance
    """
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings
