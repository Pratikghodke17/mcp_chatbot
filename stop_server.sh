#!/bin/bash
# Script to stop the MCP server

echo "Stopping MCP Server..."

# Find and kill the process by name
PID=$(ps aux | grep "[p]ython3 mcp_server.py" | awk '{print $2}')

if [ -z "$PID" ]; then
    echo "MCP Server (mcp_server.py) is not running"
else
    echo "Found MCP Server process: $PID"
    kill $PID 2>/dev/null
    sleep 1
    
    # Check if it's still running
    if ps -p $PID > /dev/null 2>&1; then
        echo "Force killing process..."
        kill -9 $PID 2>/dev/null
    fi
    
    echo "MCP Server stopped"
fi

# Find and kill any process using port 8000
PORT_PID=$(lsof -ti :8000 2>/dev/null || fuser 8000/tcp 2>/dev/null | awk '{print $NF}' || ss -tlnp 2>/dev/null | grep ':8000' | grep -oP 'pid=\K[0-9]+' | head -1)

if [ -n "$PORT_PID" ]; then
    echo "Found process using port 8000: $PORT_PID"
    kill $PORT_PID 2>/dev/null
    sleep 1
    
    # Check if it's still running
    if ps -p $PORT_PID > /dev/null 2>&1; then
        echo "Force killing process on port 8000..."
        kill -9 $PORT_PID 2>/dev/null
    fi
    echo "Process on port 8000 killed"
fi

# Verify port is free
sleep 1
if netstat -tuln 2>/dev/null | grep -q ":8000" || ss -tuln 2>/dev/null | grep -q ":8000"; then
    echo "Warning: Port 8000 is still in use"
    echo "You may need to manually kill the process or use a different port"
    echo "To find the process: lsof -i :8000 or ss -tlnp | grep :8000"
else
    echo "Port 8000 is now free"
fi


