#!/bin/bash
# Quick test script to check if MCP server and API server are accessible

echo "=========================================="
echo "Testing MCP Server and API Server Setup"
echo "=========================================="
echo ""

# Check if MCP server is running
echo "1. Checking MCP Server (port 8000)..."
if curl -s http://127.0.0.1:8000/health > /dev/null 2>&1; then
    echo "   ✅ MCP Server is running on port 8000"
    curl -s http://127.0.0.1:8000/health | python3 -m json.tool 2>/dev/null || echo "   Response received"
else
    echo "   ❌ MCP Server is NOT running on port 8000"
    echo "   Start it with: python3 mcp_server.py"
fi
echo ""

# Check if API server is accessible
echo "2. Checking API Server (port 8091)..."
if curl -s -m 2 http://127.0.0.1:8091/ > /dev/null 2>&1; then
    echo "   ✅ API Server is accessible on port 8091"
else
    echo "   ⚠️  API Server may not be running or accessible on port 8091"
    echo "   Make sure the API server is started"
fi
echo ""

# Test MCP server endpoint
echo "3. Testing MCP Server searchCatalogObject endpoint..."
if curl -s http://127.0.0.1:8000/health > /dev/null 2>&1; then
    response=$(curl -s -X POST http://127.0.0.1:8000/searchCatalogObject \
        -H "Content-Type: application/json" \
        -d '{"type": "chargePlan", "name": "ALL"}' \
        -w "\nHTTP_CODE:%{http_code}" 2>&1)
    
    http_code=$(echo "$response" | grep -o "HTTP_CODE:[0-9]*" | cut -d: -f2)
    body=$(echo "$response" | sed 's/HTTP_CODE:[0-9]*$//')
    
    if [ "$http_code" = "200" ]; then
        echo "   ✅ MCP Server endpoint is working!"
        echo "   Response preview:"
        echo "$body" | python3 -m json.tool 2>/dev/null | head -20 || echo "$body" | head -5
    else
        echo "   ⚠️  Got HTTP $http_code"
        echo "   Response: $body" | head -5
    fi
else
    echo "   ❌ Cannot test - MCP Server is not running"
fi
echo ""

echo "=========================================="
echo "To start the MCP server:"
echo "  cd /home/si_jrcsapp/pratik/JRCS-SRC/jrcs/mcp-chatbot"
echo "  python3 mcp_server.py"
echo ""
echo "To use the chatbot:"
echo "  python3 chatbot.py \"list of chargeplan\""
echo "=========================================="


