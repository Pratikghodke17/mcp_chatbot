#!/usr/bin/env python3
"""
Flask API wrapper for the Catalog Chatbot
Exposes the chatbot functionality via REST API for UI integration
"""

import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from chatbot import CatalogChatbot

app = Flask(__name__)

# Configure CORS based on environment
import os
CORS_ORIGINS = os.getenv('CORS_ORIGINS', '*').split(',')
# In production, restrict CORS to specific origins
# Set CORS_ORIGINS environment variable: CORS_ORIGINS=http://10.142.124.206:4200,http://localhost:4200
CORS(app, resources={
    r"/*": {
        "origins": CORS_ORIGINS,
        "methods": ["GET", "POST", "OPTIONS"],
        "allow-headers": ["Content-Type", "Authorization"]
    }
})

# Initialize chatbot instance
chatbot = None

def get_chatbot():
    """Get or create chatbot instance"""
    global chatbot
    if chatbot is None:
        # Check for MCP server URL from environment or use default
        import os
        from config import Config
        mcp_url = os.getenv('MCP_SERVER_URL') or Config.get_mcp_server_url()
        print(f"[API] Connecting to MCP server at: {mcp_url}")
        chatbot = CatalogChatbot(mcp_server_url=mcp_url)
    return chatbot

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "chatbot-api"})

@app.route('/chat', methods=['POST'])
def chat():
    """
    Chat endpoint - processes natural language queries
    
    Request body:
    {
        "message": "list all chargeplan"
    }
    
    Response:
    {
        "success": true,
        "response": "Formatted response text",
        "data": {...}  // Raw data if needed
    }
    """
    try:
        # Get request data
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({
                "success": False,
                "error": "Missing 'message' field in request body"
            }), 400
        
        message = data['message'].strip()
        if not message:
            return jsonify({
                "success": False,
                "error": "Message cannot be empty"
            }), 400
        
        # Process query using chatbot
        chatbot_instance = get_chatbot()
        result = chatbot_instance.process_query(message)
        
        # Check if query was successful
        if not result.get("success", True):
            # Query failed - return error response
            error_info = result.get("error", {})
            if isinstance(error_info, dict):
                error_message = error_info.get("message", "Unknown error occurred")
                # Extract nested error message if present
                if isinstance(error_message, dict):
                    error_message = error_message.get("message", str(error_message))
            else:
                error_message = str(error_info) if error_info else "Unknown error occurred"
            
            # Check if it's a connection error and provide helpful message
            if "Connection" in error_message or "Connection refused" in error_message:
                import os
                from config import Config
                mcp_url = os.getenv('MCP_SERVER_URL') or Config.get_mcp_server_url()
                error_message += f"\n\n💡 Make sure the MCP server is running at: {mcp_url}"
                error_message += f"\n   Start it with: ./start.sh server"
            
            return jsonify({
                "success": False,
                "response": f"❌ Error: {error_message}",
                "error": error_message,
                "data": result.get("data"),
                "parsed": result.get("parsed")
            })
        
        # Format response for successful query
        formatted_response = chatbot_instance.format_response(result)
        
        # Return response
        return jsonify({
            "success": True,
            "response": formatted_response,
            "data": result.get("data"),
            "parsed": result.get("parsed")
        })
        
    except Exception as e:
        import traceback
        error_msg = str(e)
        traceback.print_exc()
        # Log the error for debugging
        print(f"[API Error] {error_msg}")
        return jsonify({
            "success": False,
            "response": f"❌ Internal server error: {error_msg}",
            "error": f"Internal server error: {error_msg}"
        }), 500

@app.route('/api/info', methods=['GET'])
def info():
    """Get API information"""
    return jsonify({
        "name": "Catalog Chatbot API",
        "version": "1.0.0",
        "endpoints": {
            "/health": "GET - Health check",
            "/chat": "POST - Process chat message",
            "/api/info": "GET - API information"
        }
    })

if __name__ == '__main__':
    import os
    
    # Get configuration from environment variables
    port = int(os.getenv('CHATBOT_API_PORT', '5000'))
    host = os.getenv('CHATBOT_API_HOST', '0.0.0.0')
    
    # Debug mode: Only enable in development (set FLASK_ENV=development or FLASK_DEBUG=1)
    # In production, use a production WSGI server like gunicorn or waitress
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() in ('true', '1', 'yes')
    flask_env = os.getenv('FLASK_ENV', 'production').lower()
    
    # Only enable debug if explicitly set to development
    if flask_env == 'development':
        debug_mode = True
    
    from config import Config
    mcp_url = os.getenv('MCP_SERVER_URL') or Config.get_mcp_server_url()
    
    if debug_mode:
        print("⚠️  WARNING: Running in DEBUG mode - NOT suitable for production!")
        print("   Set FLASK_ENV=production and FLASK_DEBUG=False for production")
        print("   Or use a production WSGI server: gunicorn chatbot_api:app\n")
    
    print(f"Starting Chatbot API on http://{host}:{port}")
    print(f"Environment: {flask_env}")
    print(f"Debug mode: {debug_mode}")
    print(f"MCP Server URL: {mcp_url}")
    print(f"Access the API at: http://10.142.124.206:{port} or http://127.0.0.1:{port}")
    print(f"\n⚠️  IMPORTANT: Make sure the MCP server is running at {mcp_url}")
    print(f"   Start it with: ./start.sh server")
    print(f"   Or: python mcp_server.py\n")
    
    # For production, use a production WSGI server instead:
    # gunicorn -w 4 -b 0.0.0.0:5000 chatbot_api:app
    # or
    # waitress-serve --host=0.0.0.0 --port=5000 chatbot_api:app
    app.run(host=host, port=port, debug=debug_mode)

