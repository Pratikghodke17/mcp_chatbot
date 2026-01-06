#!/bin/bash
# Production startup script for Chatbot API
# This script starts the API in production mode using a production WSGI server

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}Chatbot API - Production Mode${NC}"
echo -e "${BLUE}========================================${NC}"

# Load environment variables from .env file if it exists
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "${SCRIPT_DIR}/.env" ]; then
    echo -e "${GREEN}Loading environment variables from .env file...${NC}"
    set -a
    source "${SCRIPT_DIR}/.env"
    set +a
fi

# Set production environment
export FLASK_ENV=production
export FLASK_DEBUG=False
export PRODUCTION=true

# Configuration
CHATBOT_API_PORT=${CHATBOT_API_PORT:-5000}
CHATBOT_API_HOST=${CHATBOT_API_HOST:-0.0.0.0}
MCP_PORT=${MCP_PORT:-8000}
MCP_URL=${MCP_SERVER_URL:-http://10.142.124.206:${MCP_PORT}}
GUNICORN_WORKERS=${GUNICORN_WORKERS:-4}

export MCP_SERVER_URL=${MCP_URL}
export CHATBOT_API_PORT=${CHATBOT_API_PORT}
export CHATBOT_API_HOST=${CHATBOT_API_HOST}

echo -e "\n${GREEN}Production Configuration:${NC}"
echo -e "  Host: ${CHATBOT_API_HOST}"
echo -e "  Port: ${CHATBOT_API_PORT}"
echo -e "  MCP Server: ${MCP_URL}"
echo -e "  Environment: production"
echo -e "  Debug: False"

# Check if Flask is installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo -e "\n${YELLOW}Installing dependencies...${NC}"
    pip3 install -r requirements.txt
fi

# Try to use Gunicorn (preferred for Linux/Unix)
if command -v gunicorn &> /dev/null || python3 -c "import gunicorn" 2>/dev/null; then
    echo -e "\n${GREEN}Starting with Gunicorn (${GUNICORN_WORKERS} workers)...${NC}"
    echo -e "${GREEN}API will be available at: http://${CHATBOT_API_HOST}:${CHATBOT_API_PORT}${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
    gunicorn -w ${GUNICORN_WORKERS} \
             -b ${CHATBOT_API_HOST}:${CHATBOT_API_PORT} \
             --access-logfile - \
             --error-logfile - \
             --timeout 120 \
             --keep-alive 5 \
             chatbot_api:app

# Fallback to Waitress (cross-platform)
elif command -v waitress-serve &> /dev/null || python3 -c "import waitress" 2>/dev/null; then
    echo -e "\n${GREEN}Starting with Waitress...${NC}"
    echo -e "${GREEN}API will be available at: http://${CHATBOT_API_HOST}:${CHATBOT_API_PORT}${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
    waitress-serve --host=${CHATBOT_API_HOST} \
                   --port=${CHATBOT_API_PORT} \
                   --threads=4 \
                   chatbot_api:app

# Fallback to Flask (NOT recommended for production)
else
    echo -e "\n${RED}⚠️  WARNING: No production WSGI server found!${NC}"
    echo -e "${YELLOW}For production, install one of:${NC}"
    echo -e "  pip install gunicorn    # Recommended for Linux/Unix"
    echo -e "  pip install waitress   # Cross-platform alternative"
    echo -e "\n${YELLOW}Falling back to Flask development server (NOT recommended)${NC}"
    echo -e "${GREEN}API will be available at: http://${CHATBOT_API_HOST}:${CHATBOT_API_PORT}${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
    python3 chatbot_api.py
fi

