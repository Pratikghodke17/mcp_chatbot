#!/usr/bin/env python3
"""
Configuration module for MCP Server and Chatbot

This module manages two separate server configurations:
1. MCP Server: The server that runs on MCP_PORT (default: 8000)
2. API Server: The external API server that runs on a different port (configured via environment variables)

When the MCP server receives requests, it forwards them to the API server endpoint.

All configuration is read from environment variables. See .env file for configuration values.
"""

import os
from typing import Optional


def _load_env_file():
    """
    Load environment variables from .env file if it exists
    This allows configuration to be stored in a separate file
    """
    env_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_file):
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                if not line or line.startswith('#'):
                    continue
                # Parse KEY=VALUE format
                if '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    # Only set if not already in environment
                    if key and key not in os.environ:
                        os.environ[key] = value


# Load .env file on module import
_load_env_file()


class Config:
    """
    Configuration class for MCP Server and Chatbot
    
    IMPORTANT: MCP Server and API Server run on DIFFERENT ports:
    - MCP Server: Runs on MCP_PORT (default: 8000) - this is where clients connect
    - API Server: Runs on a different port (configured via API_BASE_URL) - this is where MCP server forwards requests
    
    All configuration values are read from environment variables (can be set via .env file or system environment).
    """
    
    # ============================================================================
    # MCP Server Configuration
    # ============================================================================
    # These settings control where the MCP server itself runs
    # Clients will connect to the MCP server on this port
    MCP_PORT: int = int(os.getenv('MCP_PORT', '8000'))
    MCP_HOST: str = os.getenv('MCP_HOST', '10.142.124.206')
    
    # ============================================================================
    # API Server Configuration
    # ============================================================================
    # These settings control where the MCP server forwards requests to
    # The API server runs independently on a different port
    # When MCP server receives a request, it calls the API server at this URL
    API_BASE_URL: str = os.getenv('API_BASE_URL', 'http://10.142.124.206:8051')
    API_ENDPOINT: str = os.getenv('API_ENDPOINT', '/searchCatalogueObject')
    
    # Authentication (if required)
    API_TOKEN: Optional[str] = os.getenv('API_TOKEN', None)
    API_USERNAME: Optional[str] = os.getenv('API_USERNAME', None)
    API_PASSWORD: Optional[str] = os.getenv('API_PASSWORD', None)
    
    # Request timeout
    REQUEST_TIMEOUT: int = int(os.getenv('REQUEST_TIMEOUT', '30'))
    
    # ============================================================================
    # AI Model Configuration
    # ============================================================================
    # Gemini AI Configuration (Primary - try first)
    GEMINI_API_KEY: Optional[str] = os.getenv('GEMINI_API_KEY', None)
    GEMINI_MODEL: str = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
    GEMINI_API_URL: str = os.getenv('GEMINI_API_URL', 'https://generativelanguage.googleapis.com/v1beta/models')
    USE_GEMINI: bool = os.getenv('USE_GEMINI', 'true').lower() in ('true', '1', 'yes')
    
    # Ollama Configuration (Fallback - local, free, no rate limits)
    # Install Ollama from: https://ollama.ai/
    # Then run: ollama pull llama3.2
    OLLAMA_API_URL: str = os.getenv('OLLAMA_API_URL', 'http://localhost:11434/api/generate')
    OLLAMA_MODEL: str = os.getenv('OLLAMA_MODEL', 'llama3.2')
    USE_OLLAMA: bool = os.getenv('USE_OLLAMA', 'true').lower() in ('true', '1', 'yes')
    
    @classmethod
    def get_auth_headers(cls) -> dict:
        """
        Get authentication headers if configured
        
        Returns:
            Dictionary with authentication headers
        """
        headers = {}
        
        if cls.API_TOKEN:
            headers['Authorization'] = f'Bearer {cls.API_TOKEN}'
        elif cls.API_USERNAME and cls.API_PASSWORD:
            import base64
            credentials = f"{cls.API_USERNAME}:{cls.API_PASSWORD}"
            encoded = base64.b64encode(credentials.encode()).decode()
            headers['Authorization'] = f'Basic {encoded}'
        
        return headers
    
    @classmethod
    def get_mcp_server_url(cls) -> str:
        """
        Get the MCP server URL where clients connect to
        
        Returns:
            URL of the MCP server (e.g., "http://127.0.0.1:8000")
            This is the port the MCP server runs on, NOT the API server port
        """
        return f"http://{cls.MCP_HOST}:{cls.MCP_PORT}"
    
    @classmethod
    def get_api_url(cls) -> str:
        """
        Get the full API server URL that the MCP server forwards requests to
        
        Returns:
            Full URL including endpoint (e.g., "http://127.0.0.1:8091/searchCatalogueObject")
            This points to the API server which runs on a different port than the MCP server
        """
        return f"{cls.API_BASE_URL}{cls.API_ENDPOINT}"


