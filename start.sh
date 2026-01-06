#!/bin/bash
# Startup script for MCP Server and Chatbot

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}MCP Server and Chatbot Startup${NC}"
echo -e "${BLUE}========================================${NC}"

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}Error: python3 is not installed${NC}"
    exit 1
fi

# Load environment variables from .env file if it exists
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "${SCRIPT_DIR}/.env" ]; then
    echo -e "${GREEN}Loading environment variables from .env file...${NC}"
    set -a  # automatically export all variables
    source "${SCRIPT_DIR}/.env"
    set +a  # stop automatically exporting
fi

# Set default values (will be overridden by .env or environment variables)
MCP_PORT=${MCP_PORT:-8000}
API_BASE_URL=${API_BASE_URL:-http://10.142.124.206:8051}

echo -e "\n${GREEN}Configuration:${NC}"
echo -e "  MCP Port: ${MCP_PORT}"
echo -e "  API URL: ${API_BASE_URL}"

# Check if MCP server should be started
if [ "$1" = "server" ] || [ "$1" = "" ]; then
    echo -e "\n${GREEN}Starting MCP Server...${NC}"
    echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
    python3 mcp_server.py ${MCP_PORT} ${API_BASE_URL}
elif [ "$1" = "chatbot" ]; then
    echo -e "\n${GREEN}Starting Chatbot...${NC}"
    MCP_URL=${MCP_SERVER_URL:-http://127.0.0.1:${MCP_PORT}}
    if [ -n "$2" ]; then
        # Command line query mode
        python3 chatbot.py ${MCP_URL} "$2"
    else
        # Interactive mode
        python3 chatbot.py ${MCP_URL}
    fi
elif [ "$1" = "api" ]; then
    echo -e "\n${GREEN}Starting Chatbot API...${NC}"
    
    # Check if running in production mode
    PRODUCTION=${PRODUCTION:-false}
    if [ "$2" = "production" ] || [ "$PRODUCTION" = "true" ]; then
        echo -e "${GREEN}Starting in PRODUCTION mode...${NC}"
        export FLASK_ENV=production
        export FLASK_DEBUG=False
        
        # Check if gunicorn is available (preferred for production)
        if command -v gunicorn &> /dev/null || python3 -c "import gunicorn" 2>/dev/null; then
            echo -e "${GREEN}Using Gunicorn (production WSGI server)${NC}"
            CHATBOT_API_PORT=${CHATBOT_API_PORT:-5000}
            CHATBOT_API_HOST=${CHATBOT_API_HOST:-0.0.0.0}
            MCP_URL=${MCP_SERVER_URL:-http://10.142.124.206:${MCP_PORT}}
            export MCP_SERVER_URL=${MCP_URL}
            export CHATBOT_API_PORT=${CHATBOT_API_PORT}
            export CHATBOT_API_HOST=${CHATBOT_API_HOST}
            WORKERS=${GUNICORN_WORKERS:-4}
            echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
            gunicorn -w ${WORKERS} -b ${CHATBOT_API_HOST}:${CHATBOT_API_PORT} --access-logfile - --error-logfile - chatbot_api:app
        # Check if waitress is available (alternative for production)
        elif command -v waitress-serve &> /dev/null || python3 -c "import waitress" 2>/dev/null; then
            echo -e "${GREEN}Using Waitress (production WSGI server)${NC}"
            CHATBOT_API_PORT=${CHATBOT_API_PORT:-5000}
            CHATBOT_API_HOST=${CHATBOT_API_HOST:-0.0.0.0}
            MCP_URL=${MCP_SERVER_URL:-http://10.142.124.206:${MCP_PORT}}
            export MCP_SERVER_URL=${MCP_URL}
            export CHATBOT_API_PORT=${CHATBOT_API_PORT}
            export CHATBOT_API_HOST=${CHATBOT_API_HOST}
            echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
            waitress-serve --host=${CHATBOT_API_HOST} --port=${CHATBOT_API_PORT} chatbot_api:app
        else
            echo -e "${YELLOW}⚠️  WARNING: No production WSGI server found!${NC}"
            echo -e "${YELLOW}Install gunicorn: pip install gunicorn${NC}"
            echo -e "${YELLOW}Or install waitress: pip install waitress${NC}"
            echo -e "${YELLOW}Falling back to Flask development server (NOT recommended for production)${NC}\n"
            export FLASK_ENV=production
            export FLASK_DEBUG=False
            CHATBOT_API_PORT=${CHATBOT_API_PORT:-5000}
            CHATBOT_API_HOST=${CHATBOT_API_HOST:-0.0.0.0}
            MCP_URL=${MCP_SERVER_URL:-http://10.142.124.206:${MCP_PORT}}
            export MCP_SERVER_URL=${MCP_URL}
            export CHATBOT_API_PORT=${CHATBOT_API_PORT}
            export CHATBOT_API_HOST=${CHATBOT_API_HOST}
            python3 chatbot_api.py
        fi
    else
        echo -e "${YELLOW}Starting in DEVELOPMENT mode${NC}"
        echo -e "${YELLOW}For production, use: ./start.sh api production${NC}"
        echo -e "${YELLOW}Press Ctrl+C to stop${NC}\n"
        # Check if Flask is installed
        if ! python3 -c "import flask" 2>/dev/null; then
            echo -e "${YELLOW}Flask not found. Installing dependencies...${NC}"
            pip3 install -r requirements.txt
        fi
        export FLASK_ENV=development
        export FLASK_DEBUG=True
        CHATBOT_API_PORT=${CHATBOT_API_PORT:-5000}
        CHATBOT_API_HOST=${CHATBOT_API_HOST:-0.0.0.0}
        MCP_URL=${MCP_SERVER_URL:-http://10.142.124.206:${MCP_PORT}}
        export MCP_SERVER_URL=${MCP_URL}
        export CHATBOT_API_PORT=${CHATBOT_API_PORT}
        export CHATBOT_API_HOST=${CHATBOT_API_HOST}
        python3 chatbot_api.py
    fi
elif [ "$1" = "test" ]; then
    echo -e "\n${GREEN}Running tests...${NC}"
    python3 test_example.py
else
    echo -e "\n${YELLOW}Usage:${NC}"
    echo -e "  ./start.sh              # Start MCP server"
    echo -e "  ./start.sh server       # Start MCP server"
    echo -e "  ./start.sh chatbot      # Start chatbot (interactive)"
    echo -e "  ./start.sh chatbot \"query\"  # Run chatbot with query"
    echo -e "  ./start.sh api          # Start chatbot API (development mode)"
    echo -e "  ./start.sh api production  # Start chatbot API (production mode)"
    echo -e "  ./start.sh test         # Run tests"
    echo -e "\n${YELLOW}Environment Variables:${NC}"
    echo -e "  MCP_PORT        - MCP server port (default: 8000)"
    echo -e "  API_BASE_URL   - API server URL (default: http://10.142.124.206:8051)"
    echo -e "  MCP_SERVER_URL - MCP server URL for chatbot (default: http://10.142.124.206:8000)"
    echo -e "  CHATBOT_API_PORT - Chatbot API port (default: 5000)"
    echo -e "  CHATBOT_API_HOST - Chatbot API host (default: 0.0.0.0)"
    echo -e "  FLASK_ENV - Flask environment (development/production)"
    echo -e "  FLASK_DEBUG - Enable debug mode (True/False)"
    echo -e "  CORS_ORIGINS - Comma-separated list of allowed CORS origins"
    echo -e "  GUNICORN_WORKERS - Number of gunicorn workers (default: 4)"
fi


