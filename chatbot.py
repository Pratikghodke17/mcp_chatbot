#!/usr/bin/env python3
"""
Chatbot for SearchCatalogObject API
Parses natural language queries and calls the MCP server
Uses Gemini AI for enhanced query understanding and response generation
Uses only Python's built-in packages (stdlib)
"""

import json
import urllib.request
import urllib.parse
import re
from typing import Dict, Any, Optional, Tuple

try:
    from config import Config
except ImportError:
    # Fallback if config module not available
    class Config:
        MCP_PORT = 8000
        MCP_HOST = "127.0.0.1"  # Use 127.0.0.1 instead of localhost to avoid DNS issues
        REQUEST_TIMEOUT = 30
        GEMINI_API_KEY = None
        GEMINI_MODEL = "gemini-pro"
        USE_GEMINI = False
        @classmethod
        def get_mcp_server_url(cls):
            return f"http://{cls.MCP_HOST}:{cls.MCP_PORT}"


class OllamaClient:
    """Client for Ollama (Local AI, free, no rate limits)"""
    
    def __init__(self, api_url: str = "http://localhost:11434/api/generate", model: str = "llama3.2"):
        """
        Initialize Ollama client
        
        Args:
            api_url: Ollama API URL (default: http://localhost:11434/api/generate)
            model: Model name (default: llama3.2)
        """
        self.api_url = api_url or getattr(Config, 'OLLAMA_API_URL', 'http://localhost:11434/api/generate')
        self.model = model or getattr(Config, 'OLLAMA_MODEL', 'llama3.2')
        self.enabled = True  # Always enabled if initialized
    
    def generate_content(self, prompt: str, system_instruction: Optional[str] = None) -> Optional[str]:
        """
        Generate content using Ollama API
        
        Args:
            prompt: User prompt/query
            system_instruction: Optional system instruction
        
        Returns:
            Generated response text or None if error
        """
        if not self.enabled:
            return None
        
        try:
            # Combine system instruction with prompt
            full_prompt = prompt
            if system_instruction:
                full_prompt = f"{system_instruction}\n\n{prompt}"
            
            payload = {
                "model": self.model,
                "prompt": full_prompt,
                "stream": False
            }
            
            json_payload = json.dumps(payload).encode('utf-8')
            
            req = urllib.request.Request(
                self.api_url,
                data=json_payload,
                headers={
                    'Content-Type': 'application/json',
                },
                method='POST'
            )
            
            timeout = getattr(Config, 'REQUEST_TIMEOUT', 60)  # Longer timeout for local model
            with urllib.request.urlopen(req, timeout=timeout) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                
                if 'response' in response_data:
                    return response_data['response']
            
            return None
            
        except urllib.error.URLError as e:
            print(f"[Ollama] ⚠️ Cannot connect to Ollama. Make sure Ollama is running.")
            print(f"[Ollama] Start Ollama: ollama serve")
            return None
        except Exception as e:
            print(f"[Ollama] Error: {str(e)}")
            return None
    
    def enhance_response(self, query: str, data: Dict[str, Any], formatted_response: str) -> str:
        """Use Ollama to enhance response based on actual data"""
        if not self.enabled:
            return formatted_response
        
        system_instruction = """You are an expert data analyst that extracts and presents information from complex JSON structures.
Navigate through nested data structures and extract ALL relevant information based on the user's query.
Present information clearly and comprehensively in natural language."""
        
        data_str = json.dumps(data, indent=2)
        if len(data_str) > 15000:
            data_str = data_str[:15000] + "\n... (truncated)"
        
        prompt = f"""User Query: "{query}"

Complete Data Structure:
{data_str}

Extract and present ALL information relevant to the user's query. Navigate nested structures and provide comprehensive details in a clear, organized format."""
        
        enhanced = self.generate_content(prompt, system_instruction)
        return enhanced.strip() if enhanced else formatted_response


class GeminiClient:
    """Client for Google Gemini API"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.5-flash"):
        """
        Initialize Gemini client
        
        Args:
            api_key: Gemini API key
            model: Model name (default: gemini-2.5-flash)
        """
        self.api_key = api_key or getattr(Config, 'GEMINI_API_KEY', None)
        # Default to gemini-2.5-flash (fast) or gemini-2.5-pro (more capable)
        model_name = model or getattr(Config, 'GEMINI_MODEL', 'gemini-2.5-flash')
        
        # Map old model names to new ones
        model_mapping = {
            "gemini-pro": "gemini-2.5-flash",
            "gemini-1.5-flash": "gemini-2.5-flash",
            "gemini-1.5-pro": "gemini-2.5-pro",
        }
        if model_name in model_mapping:
            model_name = model_mapping[model_name]
        
        # Ensure model name has "models/" prefix
        if not model_name.startswith("models/"):
            self.model = f"models/{model_name}"
        else:
            self.model = model_name
        
        # Use v1beta API endpoint (supports more models)
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.enabled = self.api_key is not None
    
    def generate_content(self, prompt: str, system_instruction: Optional[str] = None) -> Optional[str]:
        """
        Generate content using Gemini API
        
        Args:
            prompt: User prompt/query
            system_instruction: Optional system instruction for the model
        
        Returns:
            Generated response text or None if error
        """
        if not self.enabled:
            return None
        
        try:
            # Use v1beta API endpoint (supports system instructions and newer models)
            # Model name already includes "models/" prefix, so use it directly
            url = f"{self.base_url}/{self.model}:generateContent?key={self.api_key}"
            
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }]
            }
            
            # System instruction is supported in v1beta
            if system_instruction:
                payload["systemInstruction"] = {
                    "parts": [{"text": system_instruction}]
                }
            
            json_payload = json.dumps(payload).encode('utf-8')
            
            req = urllib.request.Request(
                url,
                data=json_payload,
                headers={
                    'Content-Type': 'application/json',
                },
                method='POST'
            )
            
            timeout = getattr(Config, 'REQUEST_TIMEOUT', 30)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                
                # Extract text from response
                if 'candidates' in response_data and len(response_data['candidates']) > 0:
                    candidate = response_data['candidates'][0]
                    if 'content' in candidate and 'parts' in candidate['content']:
                        parts = candidate['content']['parts']
                        if len(parts) > 0 and 'text' in parts[0]:
                            return parts[0]['text']
            
            return None
            
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Rate limit exceeded - don't spam errors, just return None
                print(f"[Gemini] ⚠️ Rate limit exceeded (429). Please wait before making more requests.")
                return None
            else:
                print(f"[Gemini] Error: HTTP {e.code} - {e.reason}")
                if hasattr(e, 'read'):
                    try:
                        error_body = e.read().decode('utf-8')
                        error_data = json.loads(error_body)
                        error_msg = error_data.get('error', {}).get('message', error_body)
                        print(f"[Gemini] Error details: {error_msg[:300]}")
                    except:
                        pass
            return None
        except Exception as e:
            print(f"[Gemini] Error: {str(e)}")
            return None
    
    
    def create_payload_with_gemini(self, query: str) -> Optional[Dict[str, str]]:
        """
        Use Gemini to create the full API payload directly
        
        Args:
            query: Natural language query
        
        Returns:
            Dictionary with payload {"type": "...", "name": "..."} or None if fails
        """
        if not self.enabled:
            return None
        
        system_prompt = """You are a helpful assistant that creates API payloads for catalog object searches.
Extract the object type and name from the user's query and create a JSON payload.

Available object types:
- chargePlan (chargeplan, charge plan, charge plans)
- chargeLogic (chargelogic, charge logic, charge logics)
- pricingMacro (pricingmacro, pricing macro, pricing macros)
- mappingTable (mapping table, mapping tables, mappingtable, mappingtables, mapping)
- rangeTable (range table, range tables, rangetable, rangetables)
- translationTable (translation table, translation tables, translationtable, translationtables)
- chargeableItemClass (chargeable item class, chargeable item classes, chargeableitemclass)
- chargedItemClass (charged item class, charged item classes, chargeditemclass)
- allowanceLogic (allowance logic, allowance logics, allowancelogic)
- allowancePlan (allowance plan, allowance plans, allowanceplan)
- allowanceEventClass (allowance event class, allowance event classes, allowanceeventclass)
- chargeComponent (charge component, charge components, chargecomponent)
- aggregationPolicy (aggregation policy, aggregation policies, aggregationpolicy)

Return ONLY a JSON object with this exact format (no markdown, no explanation):
{"type": "objectType", "name": "objectName"}

Rules:
- If the user asks for "all" or "list", use "ALL" for the name
- If no specific name is mentioned, use "ALL"
- Use the exact API type names (e.g., "chargePlan" not "chargeplan")
- For plural forms like "mapping tables", use type "mappingTable" and name "ALL"
- Be precise and only return valid JSON"""

        user_prompt = f"Create API payload for this query: {query}"
        
        response = self.generate_content(user_prompt, system_prompt)
        
        if response:
            print(f"[Gemini] Raw payload creation response: {response[:200]}...")  # Debug output
            try:
                # Try to extract JSON from response
                response = response.strip()
                if response.startswith("```json"):
                    response = response[7:]
                if response.startswith("```"):
                    response = response[3:]
                if response.endswith("```"):
                    response = response[:-3]
                response = response.strip()
                
                payload = json.loads(response)
                obj_type = payload.get("type", "").strip()
                obj_name = payload.get("name", "ALL").strip()
                
                print(f"[Gemini] Created payload - type: {obj_type}, name: {obj_name}")  # Debug output
                
                if obj_type:
                    return {"type": obj_type, "name": obj_name if obj_name else "ALL"}
            except json.JSONDecodeError as e:
                print(f"[Gemini] JSON decode error when creating payload: {e}")
                print(f"[Gemini] Response was: {response}")
                return None
        
        return None
    
    def parse_query_with_gemini(self, query: str) -> Optional[Tuple[str, str]]:
        """
        Use Gemini to parse and understand the query
        
        Args:
            query: Natural language query
        
        Returns:
            Tuple of (type, name) or None if parsing fails
        """
        if not self.enabled:
            return None
        
        system_prompt = """You are a helpful assistant that parses queries about catalog objects.
Extract the object type and name from the user's query.

Available object types:
- chargePlan (chargeplan, charge plan)
- chargeLogic (chargelogic, charge logic)
- pricingMacro (pricingmacro, pricing macro)
- mappingTable (mapping table, mappingtable, mapping, mapping tables)
- rangeTable (range table, rangetable)
- translationTable (translation table, translationtable)
- chargeableItemClass (chargeable item class, chargeableitemclass)
- chargedItemClass (charged item class, chargeditemclass)
- allowanceLogic (allowance logic, allowancelogic)
- allowancePlan (allowance plan, allowanceplan)
- allowanceEventClass (allowance event class, allowanceeventclass)
- chargeComponent (charge component, chargecomponent)
- aggregationPolicy (aggregation policy, aggregationpolicy)

Return ONLY a JSON object with this exact format:
{"type": "objectType", "name": "objectName"}

If the user asks for "all" or "list", use "ALL" for the name.
If no specific name is mentioned, use "ALL".
Use the exact API type names (e.g., "chargePlan" not "chargeplan")."""

        user_prompt = f"Parse this query: {query}"
        
        response = self.generate_content(user_prompt, system_prompt)
        
        if response:
            print(f"[Gemini] Raw parsing response: {response[:200]}...")  # Debug output
            try:
                # Try to extract JSON from response
                # Remove markdown code blocks if present
                response = response.strip()
                if response.startswith("```json"):
                    response = response[7:]
                if response.startswith("```"):
                    response = response[3:]
                if response.endswith("```"):
                    response = response[:-3]
                response = response.strip()
                
                parsed = json.loads(response)
                obj_type = parsed.get("type", "").strip()
                obj_name = parsed.get("name", "ALL").strip()
                
                print(f"[Gemini] Parsed - type: {obj_type}, name: {obj_name}")  # Debug output
                
                if obj_type:
                    return (obj_type, obj_name if obj_name else "ALL")
            except json.JSONDecodeError as e:
                # Try to extract type and name from text response
                print(f"[Gemini] JSON decode error: {e}")
                print(f"[Gemini] Response was: {response}")
                pass
        
        return None
    
    def enhance_response(self, query: str, data: Dict[str, Any], formatted_response: str) -> str:
        """
        Use Gemini to enhance the response with natural language based on actual data
        
        Args:
            query: Original user query
            data: Response data from API
            formatted_response: Current formatted response
        
        Returns:
            Enhanced response text
        """
        if not self.enabled:
            return formatted_response
        
        # Extract the actual data structure for better context
        api_data = data
        if isinstance(data, dict) and "data" in data:
            api_data = data["data"]
        
        # Create a comprehensive prompt with the actual data
        system_instruction = """You are a helpful assistant that analyzes catalog data and provides detailed, accurate responses.
Your job is to:
1. Understand the user's query completely
2. Navigate through the JSON data structure to find ALL relevant information
3. Extract nested data structures (like period.counter, chargePlanItem, accountAssignment, etc.)
4. Present the information in a clear, organized, and natural way

CRITICAL INSTRUCTIONS:
- Analyze the ENTIRE data structure, including nested objects and arrays
- If user asks for "counter details", find and extract ALL counter information from:
  * period.counter (counter definitions)
  * chargePlanItem[].period.counterReference (counter references)
- If user asks for "account assignment", extract accountAssignment array
- If user asks for "period" or "parameters", extract period.parameter information
- Navigate through nested structures like chargePlanItem, period, etc.
- Extract ALL relevant fields, not just top-level ones
- Present information in a structured, easy-to-read format
- Use the exact values from the data - never make up information"""
        
        # Format the data nicely for Gemini
        data_str = json.dumps(api_data, indent=2)
        # Increase limit for complex nested structures (keep first 15000 chars)
        if len(data_str) > 15000:
            data_str = data_str[:15000] + "\n... (data truncated for display, but analyze what you have)"
        
        prompt = f"""User Query: "{query}"

COMPLETE DATA STRUCTURE FROM BACKEND API (analyze ALL nested structures):
{data_str}

TASK: Based on the user's query, extract and present ALL relevant information from the data structure above.

IMPORTANT:
- The data may have nested structures (objects within objects, arrays within objects)
- Navigate through ALL levels to find information related to the query
- For "counter details": Look in period.counter AND chargePlanItem[].period.counterReference
- For "account assignment": Look in accountAssignment array
- For "period" or "parameters": Look in period.parameter array
- Extract ALL matching information, not just the first match
- Present it in a clear, organized format with proper headings
- Use bullet points or structured format for readability
- Include field names, descriptions, and values from the data

Provide a comprehensive response that directly answers the user's query using ALL relevant information from the data structure."""

        enhanced = self.generate_content(prompt, system_instruction)
        
        if enhanced:
            return enhanced.strip()
        
        return formatted_response


class CatalogChatbot:
    """Chatbot that understands natural language queries about catalog objects"""
    
    # MCP Server configuration
    MCP_SERVER_URL = Config.get_mcp_server_url()
    
    def __init__(self, mcp_server_url: Optional[str] = None, use_gemini: Optional[bool] = None):
        """
        Initialize the chatbot
        
        Args:
            mcp_server_url: URL of the MCP server (default: from Config)
            use_gemini: Whether to use Gemini AI (default: from Config.USE_GEMINI)
        """
        if mcp_server_url:
            self.MCP_SERVER_URL = mcp_server_url
        
        # Initialize AI client: Use Gemini if enabled, otherwise use Ollama
        use_gemini_flag = use_gemini if use_gemini is not None else getattr(Config, 'USE_GEMINI', True)
        
        if use_gemini_flag and getattr(Config, 'GEMINI_API_KEY', None):
            # Use Gemini if enabled and API key is available
            self.gemini = GeminiClient(
                api_key=getattr(Config, 'GEMINI_API_KEY', None),
                model=getattr(Config, 'GEMINI_MODEL', 'gemini-2.5-flash')
            )
            self.ollama = None  # Don't use Ollama when Gemini is enabled
            print("[Chatbot] Gemini AI enabled")
        else:
            # Use Ollama as fallback when Gemini is disabled or unavailable
            self.gemini = None
            self.ollama = OllamaClient(
                api_url=getattr(Config, 'OLLAMA_API_URL', 'http://localhost:11434/api/generate'),
                model=getattr(Config, 'OLLAMA_MODEL', 'llama3.2')
            )
            if use_gemini_flag:
                print("[Chatbot] Gemini requested but API key not found, using Ollama")
            else:
                print("[Chatbot] Gemini disabled, using Ollama (Local, free, no rate limits)")
    
    # Type mappings - maps keywords to API types
    TYPE_MAPPINGS = {
        'chargeplan': 'chargePlan',
        'charge plan': 'chargePlan',
        'charge plans': 'chargePlan',
        'chargelogic': 'chargeLogic',
        'charge logic': 'chargeLogic',
        'charge logics': 'chargeLogic',
        'pricingmacro': 'pricingMacro',
        'pricing macro': 'pricingMacro',
        'pricing macros': 'pricingMacro',
        'mapping table': 'mappingTable',
        'mapping tables': 'mappingTable',  # Plural form
        'mappingtable': 'mappingTable',
        'mappingtables': 'mappingTable',  # Plural form
        'mapping': 'mappingTable',
        'range table': 'rangeTable',
        'range tables': 'rangeTable',  # Plural form
        'rangetable': 'rangeTable',
        'rangetables': 'rangeTable',  # Plural form
        'translation table': 'translationTable',
        'translation tables': 'translationTable',  # Plural form
        'translationtable': 'translationTable',
        'translationtables': 'translationTable',  # Plural form
        'chargeable item class': 'chargeableItemClass',
        'chargeable item classes': 'chargeableItemClass',  # Plural form
        'chargeableitemclass': 'chargeableItemClass',
        'charged item class': 'chargedItemClass',
        'charged item classes': 'chargedItemClass',  # Plural form
        'chargeditemclass': 'chargedItemClass',
        'allowance logic': 'allowanceLogic',
        'allowance logics': 'allowanceLogic',  # Plural form
        'allowancelogic': 'allowanceLogic',
        'allowance plan': 'allowancePlan',
        'allowance plans': 'allowancePlan',  # Plural form
        'allowanceplan': 'allowancePlan',
        'allowance event class': 'allowanceEventClass',
        'allowance event classes': 'allowanceEventClass',  # Plural form
        'allowanceeventclass': 'allowanceEventClass',
        'charge component': 'chargeComponent',
        'charge components': 'chargeComponent',  # Plural form
        'chargecomponent': 'chargeComponent',
        'aggregation policy': 'aggregationPolicy',
        'aggregation policies': 'aggregationPolicy',  # Plural form
        'aggregationpolicy': 'aggregationPolicy',
    }
    
    # Query patterns
    LIST_PATTERNS = [
        r'list\s+(?:all\s+)?(?:of\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'show\s+(?:me\s+)?(?:all\s+)?(?:of\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'get\s+(?:all\s+)?(?:of\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'find\s+(?:all\s+)?(?:of\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'search\s+(?:for\s+)?(?:all\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'what\s+(?:are\s+)?(?:all\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'(.+?)\s+list',
        r'all\s+(.+?)(?:\s|$|\.|,|!|\?)',
    ]
    
    SEARCH_PATTERNS = [
        r'search\s+(?:for\s+)?(.+?)\s+(?:of\s+type\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'find\s+(.+?)\s+(?:of\s+type\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'get\s+(.+?)\s+(?:of\s+type\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
        r'look\s+up\s+(.+?)\s+(?:of\s+type\s+)?(.+?)(?:\s|$|\.|,|!|\?)',
    ]
    
    
    def parse_query(self, query: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Parse a natural language query to extract type and name
        
        Args:
            query: Natural language query string
        
        Returns:
            Tuple of (type, name) or (None, None) if parsing fails
        """
        # Try Gemini first if enabled
        if self.gemini and self.gemini.enabled:
            gemini_result = self.gemini.parse_query_with_gemini(query)
            if gemini_result:
                return gemini_result
        
        # Fall back to regex-based parsing
        query_lower = query.lower().strip()
        query_original = query.strip()  # Keep original for name extraction
        
        # Check for "all" queries FIRST (before keyword matching)
        # This prevents "mapping tables" from being parsed as type="mapping", name="tables"
        if 'all' in query_lower:
            for pattern in self.LIST_PATTERNS:
                match = re.search(pattern, query_lower, re.IGNORECASE)
                if match:
                    type_str = match.group(1).strip()
                    # Remove common words
                    type_str = re.sub(r'\b(all|the|a|an|of|for|with|and|or)\b', '', type_str).strip()
                    api_type = self._map_type(type_str)
                    if api_type:
                        return (api_type, "ALL")
        
        # First, check for quoted names (highest priority)
        # Patterns like: "get chargeplan 'Name'" or "get chargeplan \"Name\""
        for keyword, api_type in self.TYPE_MAPPINGS.items():
            if keyword in query_lower:
                # Check for single-quoted name: '...'
                single_quote_match = re.search(
                    rf'{re.escape(keyword)}\s+[\'"]?([^\'"]+)[\'"]',
                    query_original,
                    re.IGNORECASE
                )
                if single_quote_match:
                    name = single_quote_match.group(1).strip().strip('\'"')
                    return (api_type, name)
                
                # Check for double-quoted name: "..."
                double_quote_match = re.search(
                    rf'{re.escape(keyword)}\s+["\']([^"\']+)["\']',
                    query_original,
                    re.IGNORECASE
                )
                if double_quote_match:
                    name = double_quote_match.group(1).strip().strip('"\'')
                    return (api_type, name)
                
                # Check for name after keyword (without quotes but with spaces/special chars)
                # Pattern: "get chargeplan Name with spaces 123.45"
                # Extract everything after the keyword until end or next common word
                name_pattern = rf'{re.escape(keyword)}\s+(.+?)(?:\s+(?:of|for|with|and|or|$)|$)'
                name_match = re.search(name_pattern, query_original, re.IGNORECASE)
                if name_match:
                    potential_name = name_match.group(1).strip()
                    # If it looks like a name (not just common words), use it
                    # Remove trailing punctuation
                    potential_name = re.sub(r'[.,!?;:]+$', '', potential_name).strip()
                    # Don't treat "all" as a name
                    # Also check if the potential name is actually part of a type name
                    # e.g., "tables" after "mapping" should be part of "mapping tables" type
                    potential_name_lower = potential_name.lower()
                    is_type_continuation = False
                    for other_keyword in self.TYPE_MAPPINGS.keys():
                        # Check if keyword + potential_name forms a known type
                        # e.g., "mapping" + "tables" = "mapping tables"
                        combined = f"{keyword} {potential_name_lower}"
                        if combined in self.TYPE_MAPPINGS:
                            is_type_continuation = True
                            break
                    
                    if not is_type_continuation and potential_name_lower not in ['all', 'the', 'a', 'an'] and len(potential_name) > 0:
                        return (api_type, potential_name)
        
        # Try to match list patterns (for "list all chargeplan" type queries)
        # (This is a fallback if "all" wasn't detected earlier)
        for pattern in self.LIST_PATTERNS:
            match = re.search(pattern, query_lower, re.IGNORECASE)
            if match:
                type_str = match.group(1).strip()
                # Remove common words
                type_str = re.sub(r'\b(all|the|a|an|of|for|with|and|or)\b', '', type_str).strip()
                api_type = self._map_type(type_str)
                if api_type:
                    return (api_type, "ALL")
        
        # Try to match search patterns (name + type)
        for pattern in self.SEARCH_PATTERNS:
            match = re.search(pattern, query_lower, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                type_str = match.group(2).strip()
                api_type = self._map_type(type_str)
                if api_type:
                    return (api_type, name)
        
        # Try direct type matching (fallback - returns ALL if no name found)
        for keyword, api_type in self.TYPE_MAPPINGS.items():
            if keyword in query_lower:
                return (api_type, "ALL")
        
        return (None, None)
    
    def _map_type(self, type_str: str) -> Optional[str]:
        """
        Map a natural language type string to API type
        
        Args:
            type_str: Natural language type description
        
        Returns:
            API type string or None if not found
        """
        type_str = type_str.lower().strip()
        
        # Remove common words that might interfere
        type_str = re.sub(r'\b(all|the|a|an|of|for|with|and|or)\b', '', type_str).strip()
        
        # Direct match
        if type_str in self.TYPE_MAPPINGS:
            return self.TYPE_MAPPINGS[type_str]
        
        # Try singular/plural variations for multi-word types
        # Handle "mapping tables" -> "mapping table"
        if ' ' in type_str:  # Multi-word type
            # Try removing 's' from the last word
            words = type_str.split()
            if len(words) > 1 and words[-1].endswith('s'):
                singular_last_word = words[-1][:-1]  # Remove 's'
                singular_type = ' '.join(words[:-1] + [singular_last_word])
                if singular_type in self.TYPE_MAPPINGS:
                    return self.TYPE_MAPPINGS[singular_type]
        
        # Try singular/plural variations for single-word types
        if type_str.endswith('s') and ' ' not in type_str:
            singular = type_str[:-1]
            if singular in self.TYPE_MAPPINGS:
                return self.TYPE_MAPPINGS[singular]
        
        # Partial match (check if any keyword is contained in type_str)
        for keyword, api_type in self.TYPE_MAPPINGS.items():
            # Check if keyword matches the type_str (allowing for extra words)
            # e.g., "mapping tables" should match "mapping table"
            if keyword in type_str:
                # Make sure it's not a false match (e.g., "table" matching "mapping table")
                # Check if the keyword appears as a whole word or phrase
                if re.search(r'\b' + re.escape(keyword) + r'\b', type_str):
                    return api_type
        
        return None
    
    def search_catalog(self, obj_type: str, obj_name: str = "ALL") -> Dict[str, Any]:
        """
        Call the MCP server to search catalog objects
        
        Args:
            obj_type: Type of catalog object
            obj_name: Name of the object or "ALL"
        
        Returns:
            Dictionary containing the response
        """
        payload = {
            "type": obj_type,
            "name": obj_name
        }
        
        json_payload = json.dumps(payload).encode('utf-8')
        
        url = f"{self.MCP_SERVER_URL}/searchCatalogObject"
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
            timeout = getattr(Config, 'REQUEST_TIMEOUT', 30)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                response_data = json.loads(response.read().decode('utf-8'))
                return response_data
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8')
            try:
                error_data = json.loads(error_body)
            except:
                error_data = {"message": error_body}
            return {
                "success": False,
                "error": {
                    "code": e.code,
                    "message": error_data
                }
            }
        except urllib.error.URLError as e:
            return {
                "success": False,
                "error": {
                    "code": 500,
                    "message": f"Connection error: {str(e)}. Make sure MCP server is running."
                }
            }
    
    def process_query(self, query: str, use_gemini_payload: bool = False) -> Dict[str, Any]:
        """
        Process a natural language query and return results
        
        Args:
            query: Natural language query string
            use_gemini_payload: If True, use Gemini to create payload directly (alternative approach)
        
        Returns:
            Dictionary containing the response
        """
        # Approach 1: Let Gemini create the payload directly
        if use_gemini_payload and self.gemini and self.gemini.enabled:
            print(f"[Chatbot] Using Gemini to create payload directly...")
            payload = self.gemini.create_payload_with_gemini(query)
            if payload:
                obj_type = payload.get("type")
                obj_name = payload.get("name", "ALL")
                print(f"[Chatbot] Gemini created payload: {payload}")
                # Call the API with Gemini-created payload
                result = self.search_catalog(obj_type, obj_name)
            else:
                print(f"[Chatbot] Gemini failed to create payload, falling back to parsing...")
                # Fall through to Approach 2
                obj_type, obj_name = self.parse_query(query)
                if not obj_type:
                    return {
                        "success": False,
                        "error": {
                            "message": f"Could not understand the query: '{query}'. Please specify a catalog object type like 'chargeplan', 'chargelogic', or 'mappingTable'."
                        },
                        "suggestions": list(self.TYPE_MAPPINGS.keys())[:10]
                    }
                print(f"[Chatbot] Parsed query (fallback) - type: {obj_type}, name: {obj_name}")
                result = self.search_catalog(obj_type, obj_name)
        else:
            # Approach 2: Parse query first, then create payload (current/default approach)
            # Parse the query
            obj_type, obj_name = self.parse_query(query)
            
            if not obj_type:
                return {
                    "success": False,
                    "error": {
                        "message": f"Could not understand the query: '{query}'. Please specify a catalog object type like 'chargeplan', 'chargelogic', or 'mappingTable'."
                    },
                    "suggestions": list(self.TYPE_MAPPINGS.keys())[:10]
                }
            
            print(f"[Chatbot] Parsed query - type: {obj_type}, name: {obj_name}")
            print(f"[Chatbot] Creating payload: {{'type': '{obj_type}', 'name': '{obj_name}'}}")
            
            # Call the API
            result = self.search_catalog(obj_type, obj_name)
        
        # Log the raw result for debugging
        # print(f"\n[Chatbot] Raw result from MCP server:")
        # print(json.dumps(result, indent=2))
        
        # Format the response
        if result.get("success", True):
            return {
                "success": True,
                "query": query,
                "parsed": {
                    "type": obj_type,
                    "name": obj_name
                },
                "data": result.get("data", result)
            }
        else:
            return result
    
    def _extract_items_from_response(self, api_response: Any, obj_type: str) -> list:
        """
        Extract items from API response for any object type
        
        Args:
            api_response: The API response data
            obj_type: Type of object (e.g., 'chargePlan', 'mappingTable')
        
        Returns:
            List of items extracted from the response
        """
        # If response is already a list, return it
        if isinstance(api_response, list):
            return api_response
        
        # If response is not a dict, return empty list
        if not isinstance(api_response, dict):
            return []
        
        items = None
        
        # Common patterns for extracting items
        # Pattern 1: Plural key (e.g., "chargePlans", "mappingTables")
        plural_key = f"{obj_type}s"
        if plural_key in api_response:
            items = api_response[plural_key]
            if not isinstance(items, list):
                items = [items] if items else []
        
        # Pattern 2: Singular key (e.g., "chargePlan", "mappingTable")
        elif obj_type in api_response:
            obj_data = api_response[obj_type]
            if isinstance(obj_data, list):
                items = obj_data
            else:
                items = [obj_data] if obj_data else []
        
        # Pattern 3: Type-specific nested structures
        elif obj_type == "chargePlan":
            if "chargePlans" in api_response:
                items = api_response["chargePlans"]
            elif "chargePlan" in api_response:
                obj_data = api_response["chargePlan"]
                items = [obj_data] if not isinstance(obj_data, list) else obj_data
        elif obj_type == "mappingTable":
            if "mappingTableNames" in api_response:
                table_names = api_response["mappingTableNames"]
                if isinstance(table_names, dict) and "mappingTable" in table_names:
                    items = table_names["mappingTable"]
                    if not isinstance(items, list):
                        items = [items] if items else []
        elif obj_type == "chargeLogic":
            if "pricingMacroNames" in api_response:
                macro_names = api_response["pricingMacroNames"]
                if isinstance(macro_names, dict) and "pricingMacroName" in macro_names:
                    items = macro_names["pricingMacroName"]
                    if not isinstance(items, list):
                        items = [items] if items else []
        
        # Pattern 4: If response itself looks like an item (has name/id)
        if not items and ("name" in api_response or "id" in api_response):
            items = [api_response]
        
        return items if items else []
    
    def _extract_name_from_item(self, item: Any, obj_type: str) -> str:
        """
        Extract the name/identifier from an item based on object type
        
        Args:
            item: The item dictionary or object
            obj_type: Type of object
        
        Returns:
            Name/identifier string
        """
        if not isinstance(item, dict):
            return str(item)
        
        # Try common field names in order of preference
        name_fields = [
            "name",
            "id",
            f"{obj_type}Name",
            f"{obj_type}Id",
            obj_type,
            "chargePlanName",  # Specific for chargePlan
            "chargePlanId",     # Specific for chargePlan
            "mappingTableId",    # Specific for mappingTable
            "tableId",          # Alternative for mappingTable
        ]
        
        for field in name_fields:
            value = item.get(field)
            if value:
                if isinstance(value, str):
                    return value
                elif isinstance(value, dict):
                    # If it's a nested object, try to get name from it
                    return value.get("name") or value.get("id") or str(value)
        
        # Fallback: return first non-empty string value or "Unknown"
        for key, value in item.items():
            if isinstance(value, str) and value:
                return value
        
        return "Unknown"
    
    def _get_type_display_name(self, obj_type: str) -> str:
        """
        Get a human-readable display name for the object type
        
        Args:
            obj_type: API object type (e.g., 'chargePlan')
        
        Returns:
            Human-readable name (e.g., 'Charge Plan')
        """
        display_names = {
            "chargePlan": "Charge Plan",
            "chargeLogic": "Charge Logic",
            "pricingMacro": "Pricing Macro",
            "mappingTable": "Mapping Table",
            "rangeTable": "Range Table",
            "translationTable": "Translation Table",
            "chargeableItemClass": "Chargeable Item Class",
            "chargedItemClass": "Charged Item Class",
            "allowanceLogic": "Allowance Logic",
            "allowancePlan": "Allowance Plan",
            "allowanceEventClass": "Allowance Event Class",
            "chargeComponent": "Charge Component",
            "aggregationPolicy": "Aggregation Policy",
        }
        
        return display_names.get(obj_type, obj_type.replace("_", " ").title())
    
    def _extract_details_from_item(self, item: Dict[str, Any], obj_type: str) -> list:
        """
        Extract additional details from an item to display
        
        Args:
            item: The item dictionary
            obj_type: Type of object
        
        Returns:
            List of detail strings
        """
        if not isinstance(item, dict):
            return []
        
        details = []
        
        # Common detail fields to show
        common_fields = ["id", "version", "description", "status"]
        
        # Type-specific fields
        type_specific_fields = {
            "chargePlan": ["chargePlanId", "chargePlanName", "version"],
            "mappingTable": ["mappingTableId", "tableId"],
            "chargeLogic": ["pricingMacroName", "macroName"],
        }
        
        # Get fields to check
        fields_to_check = common_fields + type_specific_fields.get(obj_type, [])
        
        for key in fields_to_check:
            if key in item and item[key]:
                # Skip if it's the same as the name we're already showing
                name = self._extract_name_from_item(item, obj_type)
                if str(item[key]) != name:
                    details.append(f"{key}: {item[key]}")
        
        return details
    
    def format_response(self, result: Dict[str, Any]) -> str:
        """
        Format the result as a human-readable string
        
        Args:
            result: Result dictionary from process_query
        
        Returns:
            Formatted string response
        """
        # Log the result structure for debugging
        # print(f"\n[Chatbot] Formatting response:")
        # print(json.dumps(result, indent=2))
        
        if not result.get("success", True):
            error = result.get("error", {})
            msg = error.get("message", "Unknown error occurred")
            return f"❌ Error: {msg}"
        
        parsed = result.get("parsed", {})
        obj_type = parsed.get("type", "unknown")    
        obj_name = parsed.get("name", "ALL")
        
        data = result.get("data", {})
        
        # Log the data structure
        # print(f"\n[Chatbot] Data structure:")
        # print(json.dumps(data, indent=2))
        
        # Format based on response structure
        response_parts = [f"✅ Found results for {obj_type}"]
        
        if obj_name != "ALL":
            response_parts.append(f"Name: {obj_name}")
        
        # Try to extract meaningful data
        if isinstance(data, dict):
            # Check for common response structures - the MCP server wraps the API response in "data"
            # So we need to unwrap it
            api_response = data
            if "data" in data:
                api_response = data["data"]
            
            # Log the unwrapped response
            # print(f"\n[Chatbot] API Response structure:")
            # print(json.dumps(api_response, indent=2))
            
            # Format based on type - use generic handler for all types
            items = self._extract_items_from_response(api_response, obj_type)
            
            if items:
                if len(items) == 1:
                    item = items[0]
                    name = self._extract_name_from_item(item, obj_type)
                    type_display = self._get_type_display_name(obj_type)
                    response_parts.append(f"\n{type_display}: {name}")
                    # Add more details if available
                    if isinstance(item, dict):
                        details = self._extract_details_from_item(item, obj_type)
                        if details:
                            response_parts.append(f"  Details: {', '.join(details)}")
                else:
                    type_display = self._get_type_display_name(obj_type)
                    response_parts.append(f"\nFound {len(items)} {type_display.lower()}(s):")
                    for item in items:  # Show all items
                        name = self._extract_name_from_item(item, obj_type)
                        response_parts.append(f"  - {name}")
            else:
                # If we can't find the expected structure, show the raw data
                response_parts.append(f"\n⚠️ Could not parse response structure.")
                response_parts.append(f"Raw response: {json.dumps(api_response, indent=2)[:1000]}")
        
        elif isinstance(data, list):
            # If data is a list, format it
            response_parts.append(f"\nFound {len(data)} item(s):")
            for item in data:  # Show all items
                if isinstance(item, dict):
                    name = item.get("name") or item.get("id") or str(item)
                    response_parts.append(f"  - {name}")
                else:
                    response_parts.append(f"  - {item}")
        else:
            # Fallback for any other data type
            response_parts.append(f"\nResponse: {str(data)[:500]}")
        
        formatted_response = "\n".join(response_parts)
        
        # Enhance response with AI - use Gemini if enabled, otherwise use Ollama
        query = result.get("query", "")
        api_data_for_ai = data
        if isinstance(data, dict) and "data" in data:
            api_data_for_ai = data["data"]
        
        # Use Gemini if enabled
        if self.gemini and self.gemini.enabled:
            print(f"\n[Gemini] Analyzing data for query: '{query}'")
            enhanced = self.gemini.enhance_response(query, api_data_for_ai, formatted_response)
            if enhanced and enhanced.strip():
                print(f"[Gemini] ✅ Generated intelligent response from data")
                return enhanced
            else:
                print(f"[Gemini] ⚠️ Failed (rate limit or error), using formatted response")
        
        # Use Ollama if Gemini is disabled or unavailable
        elif self.ollama and self.ollama.enabled:
            print(f"\n[Ollama] Analyzing data for query: '{query}'")
            enhanced = self.ollama.enhance_response(query, api_data_for_ai, formatted_response)
            if enhanced and enhanced.strip():
                print(f"[Ollama] ✅ Generated intelligent response from data")
                return enhanced
            else:
                print(f"[Ollama] ⚠️ Ollama unavailable, using formatted response")
        
        return formatted_response


def interactive_chat():
    """Run an interactive chatbot session"""
    chatbot = CatalogChatbot()
    
    print("=" * 60)
    print("Catalog Search Chatbot")
    print("=" * 60)
    print("\nYou can ask questions like:")
    print("  - 'list of chargeplan'")
    print("  - 'show me all mapping tables'")
    print("  - 'get chargelogic'")
    print("  - 'search for chargeplan ABC123'")
    print("\nType 'quit' or 'exit' to stop\n")
    
    while True:
        try:
            query = input("You: ").strip()
            
            if query.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break
            
            if not query:
                continue
            
            # Process the query
            result = chatbot.process_query(query)
            
            # Format and display response
            response = chatbot.format_response(result)
            print(f"\nBot: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nBot: ❌ Error: {str(e)}\n")


if __name__ == "__main__":
    import sys
    
    # Check for command line arguments
    mcp_url = None
    if len(sys.argv) > 1:
        mcp_url = sys.argv[1]
    
    # Check environment variables
    import os
    if os.getenv('MCP_SERVER_URL'):
        mcp_url = os.getenv('MCP_SERVER_URL')
    
    if mcp_url:
        chatbot = CatalogChatbot(mcp_url)
    else:
        chatbot = CatalogChatbot()
    
    # If query provided as argument, process it
    if len(sys.argv) > 2:
        query = " ".join(sys.argv[2:])
        result = chatbot.process_query(query)
        response = chatbot.format_response(result)
        print(response)
    else:
        # Run interactive mode
        interactive_chat()


