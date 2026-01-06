#!/usr/bin/env python3
"""
Example test script demonstrating how to use the MCP server and chatbot
"""

import json
import urllib.request
import time
import subprocess
import sys
import os

def test_mcp_server_direct():
    """Test the MCP server directly with a POST request"""
    print("=" * 60)
    print("Testing MCP Server Direct API Call")
    print("=" * 60)
    
    payload = {
        "type": "chargePlan",
        "name": "ALL"
    }
    
    json_payload = json.dumps(payload).encode('utf-8')
    
    url = "http://127.0.0.1:8000/searchCatalogObject"
    req = urllib.request.Request(
        url,
        data=json_payload,
        headers={
            'Content-Type': 'application/json',
            'Content-Length': str(len(json_payload))
        },
        method='POST'
    )
    
    try:
        print(f"\nSending request to {url}")
        print(f"Payload: {json.dumps(payload, indent=2)}")
        
        with urllib.request.urlopen(req, timeout=30) as response:
            result = json.loads(response.read().decode('utf-8'))
            print(f"\n✅ Success!")
            print(f"Response: {json.dumps(result, indent=2)[:500]}...")  # Truncate for display
            return True
    except urllib.error.URLError as e:
        print(f"\n❌ Error: {e}")
        print("Make sure the MCP server is running: python3 mcp_server.py")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False


def test_chatbot():
    """Test the chatbot with sample queries"""
    print("\n" + "=" * 60)
    print("Testing Chatbot")
    print("=" * 60)
    
    try:
        from chatbot import CatalogChatbot
        
        chatbot = CatalogChatbot()
        
        test_queries = [
            "list of chargeplan",
            "show me all mapping tables",
            "get chargelogic"
        ]
        
        for query in test_queries:
            print(f"\n📝 Query: '{query}'")
            result = chatbot.process_query(query)
            
            if result.get("success", True):
                parsed = result.get("parsed", {})
                print(f"   Parsed: type={parsed.get('type')}, name={parsed.get('name')}")
                print(f"   ✅ Query understood successfully")
            else:
                error = result.get("error", {})
                print(f"   ❌ Error: {error.get('message', 'Unknown error')}")
        
        return True
    except ImportError as e:
        print(f"❌ Error importing chatbot: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def check_server_running():
    """Check if MCP server is running"""
    try:
        req = urllib.request.Request("http://127.0.0.1:8000/health")
        with urllib.request.urlopen(req, timeout=2) as response:
            return True
    except:
        return False


if __name__ == "__main__":
    print("MCP Server and Chatbot Test Script")
    print("=" * 60)
    
    # Check if server is running
    print("\n1. Checking if MCP server is running...")
    if check_server_running():
        print("   ✅ MCP server is running")
        
        # Test direct API call
        print("\n2. Testing direct MCP server API...")
        test_mcp_server_direct()
        
        # Test chatbot
        print("\n3. Testing chatbot...")
        test_chatbot()
        
    else:
        print("   ❌ MCP server is not running")
        print("\n   To start the server, run:")
        print("   python3 mcp_server.py")
        print("\n   Then run this test script again.")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Tests completed!")
    print("=" * 60)


