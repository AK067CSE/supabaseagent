"""
Lead Processor Tools

Simple tools for fetching categories, conversations, and sending payloads to backend.
Direct database queries only - NO realtime listeners.
Following Google ADK best practices with proper error handling.
"""

import os
import json
from typing import Dict, Any
from dotenv import load_dotenv
from supabase import create_client
import requests
from google.adk.tools.tool_context import ToolContext

# Load environment variables
load_dotenv()

# Global Supabase client
_supabase_client = None


def get_supabase_client():
    """Get or create Supabase client."""
    global _supabase_client
    if _supabase_client is None:
        supabase_url = os.getenv('SUPABASE_URL')
        supabase_key = os.getenv('SUPABASE_SERVICE_KEY')
        _supabase_client = create_client(supabase_url, supabase_key)
    return _supabase_client


def parse_nested_json(data):
    """Parse nested JSON strings WITHOUT changing structure."""
    if isinstance(data, str):
        try:
            parsed = json.loads(data)
            if isinstance(parsed, str):
                return parse_nested_json(parsed)
            elif isinstance(parsed, list):
                return [parse_nested_json(item) for item in parsed]
            return parsed
        except (json.JSONDecodeError, TypeError):
            return data
    elif isinstance(data, list):
        result = []
        for item in data:
            if isinstance(item, str):
                try:
                    parsed_item = json.loads(item)
                    if isinstance(parsed_item, list):
                        result.extend(parsed_item)
                    else:
                        result.append(parsed_item)
                except:
                    result.append(item)
            else:
                result.append(item)
        return result
    else:
        return data


def fetch_categories(tool_context: ToolContext) -> Dict[str, Any]:
    """
    Fetch available categories from lead_config table.
    
    Args:
        tool_context: ADK tool context for state access
    
    Returns:
        dict: Categories list and count
    """
    print("\n🔧 TOOL: fetch_categories")
    
    try:
        # Get assistant_id from state or use default
        assistant_id = tool_context.state.get("assistant_id", os.getenv('ASSISTANT_ID', 'ce145d29-7908-47ab-99c6-5ee136bb5a52'))
        
        client = get_supabase_client()
        
        response = client.table("lead_config")\
            .select("category")\
            .eq("assistant_id", assistant_id)\
            .execute()
        
        if response.data:
            categories = [item.get('category') for item in response.data if item.get('category')]
            print(f"✅ Found {len(categories)} categories: {categories}")
            
            # Store in state for reference
            tool_context.state["available_categories"] = categories
            
            return {
                "status": "success",
                "categories": categories,
                "count": len(categories)
            }
        else:
            print("⚠️ No categories found")
            return {
                "status": "success",
                "categories": ["default"],
                "count": 1
            }
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return {
            "status": "error",
            "error": str(e),
            "categories": ["default"]
        }


def fetch_conversation(session_id: str, tool_context: ToolContext) -> Dict[str, Any]:
    """
    Fetch conversation_history from session_history table.
    
    Args:
        session_id: The session ID to fetch conversation for
        tool_context: ADK tool context for state access
    
    Returns:
        dict: Conversation history and metadata
    """
    print(f"\n🔧 TOOL: fetch_conversation (session: {session_id})")
    
    try:
        # Get assistant_id from state or use default
        assistant_id = tool_context.state.get("assistant_id", os.getenv('ASSISTANT_ID', 'ce145d29-7908-47ab-99c6-5ee136bb5a52'))
        
        client = get_supabase_client()
        
        response = client.table("session_history")\
            .select("session_id, conversation_history, status, message_count")\
            .eq("session_id", session_id)\
            .eq("assistant_id", assistant_id)\
            .execute()
        
        if response.data and len(response.data) > 0:
            session_data = response.data[0]
            conversation_history = session_data.get('conversation_history', [])
            
            # Parse nested JSON
            conversation_history = parse_nested_json(conversation_history)
            
            print(f"✅ Found conversation with {len(conversation_history)} messages")
            
            # Store in state for reference
            tool_context.state["current_session_id"] = session_id
            tool_context.state["current_conversation"] = conversation_history
            
            return {
                "status": "success",
                "session_id": session_id,
                "conversation_history": conversation_history,
                "message_count": len(conversation_history),
                "db_status": session_data.get('status')
            }
        else:
            print(f"⚠️ No conversation found")
            return {
                "status": "error",
                "session_id": session_id,
                "conversation_history": [],
                "message_count": 0,
                "error": "Session not found"
            }
    
    except Exception as e:
        print(f"❌ Error: {e}")
        return {
            "status": "error",
            "session_id": session_id,
            "conversation_history": [],
            "error": str(e)
        }


def send_to_backend(payload_json: str, tool_context: ToolContext) -> Dict[str, Any]:
    """
    Send the generated lead payload to the backend API.
    
    Args:
        payload_json: JSON string of the lead payload to send
        tool_context: ADK tool context for state access
    
    Returns:
        dict: Backend response status
    """
    print(f"\n🔧 TOOL: send_to_backend")
    
    try:
        # Get backend URL from environment
        backend_url = os.getenv('BACKEND_API_URL')
        endpoint = os.getenv('LEAD_CREATION_ENDPOINT')
        
        if not backend_url or not endpoint:
            return {
                "status": "error",
                "error": "Missing BACKEND_API_URL or LEAD_CREATION_ENDPOINT in .env"
            }
        
        full_url = f"{backend_url}{endpoint}"
        
        # Parse payload
        payload = json.loads(payload_json)
        
        print(f"📡 Sending to: {full_url}")
        print(f"📦 Payload: {json.dumps(payload, indent=2)}")
        
        # Send POST request
        response = requests.post(
            full_url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            timeout=30
        )
        
        if response.status_code in [200, 201]:
            print(f"✅ Backend API success: {response.status_code}")
            
            # Store success in state
            tool_context.state["backend_sent"] = True
            tool_context.state["last_payload"] = payload
            
            return {
                "status": "success",
                "http_status": response.status_code,
                "response": response.json(),
                "message": "Lead created successfully in backend"
            }
        else:
            print(f"⚠️ Backend API error: {response.status_code}")
            return {
                "status": "error",
                "http_status": response.status_code,
                "error": response.text,
                "message": "Backend API returned error"
            }
    
    except Exception as e:
        print(f"❌ Error sending to backend: {e}")
        return {
            "status": "error",
            "error": str(e),
            "message": "Failed to send to backend API"
        }
