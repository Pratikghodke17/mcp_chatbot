#!/usr/bin/env python3
"""
MCP Server for SearchCatalogObject API
Uses only Python's built-in packages (stdlib)
"""

import json
import http.server
import socketserver
import urllib.parse
import urllib.request
from typing import Dict, Any, Optional
from datetime import datetime

try:
    from config import Config
except ImportError:
    # Fallback if config module not available
    class Config:
        API_BASE_URL = "http://10.142.124.206:8051"  # Default to API server port, use 127.0.0.1 instead of localhost
        API_ENDPOINT = "/searchCatalogueObject"
        REQUEST_TIMEOUT = 30
        @classmethod
        def get_auth_headers(cls):
            return {}


class MCPServerHandler(http.server.BaseHTTPRequestHandler):
    """HTTP handler for MCP server that exposes searchCatalogObject function"""
    
    # API configuration - can be set via environment variables
    API_BASE_URL = Config.API_BASE_URL
    API_ENDPOINT = Config.API_ENDPOINT
    REQUEST_TIMEOUT = Config.REQUEST_TIMEOUT
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def do_GET(self):
        """Handle GET requests - return server info"""
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            response = {
                "name": "SearchCatalogObject MCP Server",
                "version": "1.0.0",
                "endpoints": {
                    "/searchCatalogObject": "POST - Search catalog objects",
                    "/health": "GET - Health check"
                }
            }
            self.wfile.write(json.dumps(response).encode())
        elif self.path == '/health':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "healthy"}).encode())
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests to searchCatalogObject"""
        if self.path == '/searchCatalogObject':
            try:
                # Read request body
                content_length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(content_length)
                
                # Log incoming request
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"\n{'='*80}")
                print(f"[{timestamp}] INCOMING REQUEST")
                print(f"{'='*80}")
                print(f"Path: {self.path}")
                print(f"Method: {self.command}")
                print(f"Headers: {dict(self.headers)}")
                print(f"Content-Length: {content_length}")
                print(f"Raw Body: {body.decode('utf-8')}")
                
                # Parse JSON request
                request_data = json.loads(body.decode('utf-8'))
                print(f"Parsed Request Data: {json.dumps(request_data, indent=2)}")
                
                # Extract parameters
                obj_type = request_data.get('type', '')
                obj_name = request_data.get('name', 'ALL')
                
                print(f"Extracted Parameters:")
                print(f"  - Type: '{obj_type}'")
                print(f"  - Name: '{obj_name}'")
                
                # Validate parameters
                if not obj_type:
                    print(f"ERROR: Missing required parameter: type")
                    self.send_error(400, "Missing required parameter: type")
                    return
                
                # Call the actual API
                print(f"\nCalling API server...")
                result = self.search_catalog_object(obj_type, obj_name)
                
                # Log the result being sent back
                print(f"\n{'='*80}")
                print(f"RESPONSE TO CLIENT")
                print(f"{'='*80}")
                print(f"Full Response: {json.dumps(result, indent=2)}")
                print(f"{'='*80}\n")
                
                # Send response
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(result).encode())
                
            except json.JSONDecodeError as e:
                print(f"ERROR: Invalid JSON: {str(e)}")
                print(f"Body was: {body.decode('utf-8', errors='ignore')}")
                self.send_error(400, f"Invalid JSON: {str(e)}")
            except Exception as e:
                print(f"ERROR: Internal server error: {str(e)}")
                import traceback
                traceback.print_exc()
                self.send_error(500, f"Internal server error: {str(e)}")
        else:
            self.send_error(404, "Not Found")
    
    def search_catalog_object(self, obj_type: str, obj_name: str = "ALL") -> Dict[str, Any]:
        """
        Call the searchCatalogueObject API
        
        Args:
            obj_type: Type of catalog object (e.g., 'chargeplan', 'chargelogic', 'mappingTable')
            obj_name: Name of the object or 'ALL' to get all objects of the type
        
        Returns:
            Dictionary containing the API response
        """
        # Prepare payload
        payload = {
            "name": obj_name,
            "type": obj_type
        }
        
        # Convert to JSON
        json_payload = json.dumps(payload).encode('utf-8')
        
        # Create request
        url = f"{self.API_BASE_URL}{self.API_ENDPOINT}"
        headers = {
            'Content-Type': 'application/json',
            'Content-Length': str(len(json_payload))
        }
        # Add authentication headers if configured
        auth_headers = Config.get_auth_headers()
        headers.update(auth_headers)
        
        print(f"API Request Details:")
        print(f"  URL: {url}")
        print(f"  Method: POST")
        print(f"  Headers: {json.dumps(headers, indent=4)}")
        print(f"  Payload: {json.dumps(payload, indent=2)}")
        print(f"  Payload (raw): {json_payload.decode('utf-8')}")
        
        req = urllib.request.Request(
            url,
            data=json_payload,
            headers=headers,
            method='POST'
        )
        
        # Make the request
        try:
            print(f"\nSending request to API server...")
            with urllib.request.urlopen(req, timeout=self.REQUEST_TIMEOUT) as response:
                response_body = response.read().decode('utf-8')
                print(f"API Response Status: {response.status}")
                print(f"API Response Headers: {dict(response.headers)}")
                print(f"API Response Body (raw): {response_body}")
                
                try:
                    response_data = json.loads(response_body)
                    print(f"API Response Body (parsed): {json.dumps(response_data, indent=2)}")
                except json.JSONDecodeError:
                    print(f"WARNING: API response is not valid JSON")
                    response_data = {"raw_response": response_body}
                
                result = {
                    "success": True,
                    "data": response_data,
                    "type": obj_type,
                    "name": obj_name
                }
                print(f"Returning result with success=True")
                return result
                
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            print(f"API HTTP Error: {e.code}")
            print(f"Error Response Body: {error_body}")
            try:
                error_data = json.loads(error_body)
                print(f"Error Response (parsed): {json.dumps(error_data, indent=2)}")
            except:
                error_data = {"message": error_body}
                print(f"Error Response (raw): {error_body}")
            
            result = {
                "success": False,
                "error": {
                    "code": e.code,
                    "message": error_data
                },
                "type": obj_type,
                "name": obj_name
            }
            print(f"Returning result with success=False, error code={e.code}")
            return result
            
        except urllib.error.URLError as e:
            print(f"API Connection Error: {str(e)}")
            result = {
                "success": False,
                "error": {
                    "code": 500,
                    "message": f"Connection error: {str(e)}"
                },
                "type": obj_type,
                "name": obj_name
            }
            print(f"Returning result with success=False, connection error")
            return result
    
    def log_message(self, format, *args):
        """Override to customize logging"""
        print(f"[MCP Server] {format % args}")


def run_server(port: int = 8000, api_url: Optional[str] = None):
    """
    Run the MCP server
    
    Args:
        port: Port to run the server on (default: 8000)
        api_url: Base URL of the API server (default: from MCPServerHandler.API_BASE_URL)
    """
    if api_url:
        MCPServerHandler.API_BASE_URL = api_url
    
    handler = MCPServerHandler
    
    try:
        httpd = socketserver.TCPServer(("", port), handler)
    except OSError as e:
        if e.errno == 98:  # Address already in use
            print(f"❌ Error: Port {port} is already in use")
            print(f"\nTo fix this, you can:")
            print(f"  1. Stop the process using port {port}:")
            print(f"     ./stop_server.sh")
            print(f"  2. Or find and kill the process manually:")
            print(f"     lsof -ti :{port} | xargs kill -9")
            print(f"  3. Or use a different port:")
            print(f"     python3 mcp_server.py {port + 1}")
            print(f"     or set MCP_PORT environment variable")
            return
        else:
            raise
    
    print(f"MCP Server running on http://10.142.124.206:{port}")
    print(f"API endpoint: {MCPServerHandler.API_BASE_URL}{MCPServerHandler.API_ENDPOINT}")
    print("Press Ctrl+C to stop the server")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.shutdown()


if __name__ == "__main__":
    import sys
    
    # Parse command line arguments
    port = 8000
    api_url = None
    
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    if len(sys.argv) > 2:
        api_url = sys.argv[2]
    
    # Check for environment variables
    import os
    if os.getenv('MCP_PORT'):
        port = int(os.getenv('MCP_PORT'))
    if os.getenv('API_BASE_URL'):
        api_url = os.getenv('API_BASE_URL')
    
    run_server(port, api_url)


