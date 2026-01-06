# Catalog Chatbot with Angular UI

A complete chatbot application for searching catalog objects with both CLI and Web UI interfaces.

## Architecture

```
Angular UI (port 4200)
    ↓
Flask API (port 5000) ← REST API wrapper
    ↓
Chatbot (chatbot.py) ← Natural language processing
    ↓
MCP Server (port 8000) ← Middleware server
    ↓
External Catalog API
```

## Features

- 🤖 Natural language query processing
- 🔍 Search catalog objects (chargePlan, chargeLogic, mappingTable, etc.)
- 💬 Interactive chat interface (CLI and Web UI)
- 🌐 RESTful API for integration
- 🎨 Modern Angular web interface
- ⚡ Fast and responsive
- 🤖 AI-powered query understanding (Gemini/Ollama)

## Quick Start

### Prerequisites

- Python 3.7+
- Node.js 16+ (for Angular UI)
- npm 7+ (for Angular UI)

### Installation

1. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

2. **Install Angular dependencies:**
```bash
cd angular-ui
npm install
cd ..
```

### Running the Application

You need **3 terminal windows** to run all services:

#### Terminal 1: Start MCP Server
```bash
cd /home/si_jrcsapp/pratik/mcp-chatbot
./start.sh server
```

#### Terminal 2: Start Flask API
```bash
cd /home/si_jrcsapp/pratik/mcp-chatbot
./start.sh api
```

#### Terminal 3: Start Angular UI
```bash
cd /home/si_jrcsapp/pratik/mcp-chatbot/angular-ui
npm start
```

## Usage

### Web UI Mode

1. Make sure all three services are running (MCP Server, Flask API, Angular UI)
2. Open your browser to `http://localhost:4200`
3. Start chatting in the web interface!

Example queries:
- "list all chargeplan"
- "show me all mapping tables"
- "get chargelogic"
- "search for chargeplan ABC123"

### CLI Mode

Run the chatbot in interactive CLI mode:
```bash
./start.sh chatbot
```

Or with a query:
```bash
./start.sh chatbot "list all chargeplan"
```

### API Mode

The Flask API exposes the following endpoints:

- `GET /health` - Health check
- `POST /chat` - Send a chat message
  ```json
  {
    "message": "list all chargeplan"
  }
  ```
- `GET /api/info` - API information

## Configuration

Configuration is managed through environment variables or a `.env` file. See `config.py` for available options.

Key configuration variables:
- `MCP_PORT` - Port for MCP server (default: 8000)
- `CHATBOT_API_PORT` - Port for Flask API (default: 5000)
- `API_BASE_URL` - URL of the catalog API server
- `GEMINI_API_KEY` - Optional Gemini AI API key for enhanced processing
- `OLLAMA_API_URL` - Optional Ollama API URL for local AI processing

## Project Structure

```
mcp-chatbot/
├── chatbot_api.py          # Flask REST API
├── chatbot.py              # Chatbot core logic
├── mcp_server.py           # MCP middleware server
├── config.py               # Configuration management
├── requirements.txt        # Python dependencies
├── start.sh               # Startup script
├── angular-ui/             # Angular frontend
│   ├── src/
│   │   ├── app/
│   │   │   ├── components/ # UI components
│   │   │   └── services/   # API services
│   │   └── ...
│   └── package.json
└── README.md
```

## Troubleshooting

### Cannot connect to API
- Ensure the Flask API is running on the configured port
- Check CORS settings in `chatbot_api.py`
- Verify firewall settings

### Angular build errors
- Ensure Node.js version is 16+
- Clear `node_modules` and reinstall: `rm -rf node_modules && npm install`

### MCP server connection issues
- Verify the MCP server is running
- Check the API_BASE_URL configuration
- Review network connectivity

### "Connection refused" error
- Make sure the MCP server is running **before** starting the Flask API
- Check that the MCP server URL in config matches the actual server address

## Development

### Backend Development

The Flask API runs on port 5000 by default. Make sure CORS is enabled (already configured) for frontend integration.

### Frontend Development

The Angular UI runs on port 4200 by default. It connects to the Flask API at `http://10.142.124.206:5000` (or `http://localhost:5000` if running locally).

To change the API URL:
- Edit `angular-ui/src/environments/environment.ts`
- Or set `window.CHATBOT_API_URL` in the browser console

## License

[Add your license here]

