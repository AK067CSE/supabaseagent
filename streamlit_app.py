"""
Lead Processor Streamlit App

Interactive UI for processing customer leads:
1. Input assistant ID
2. Fetch and display all sessions
3. Select a session to view conversation
4. Generate and send payload to backend
"""

import streamlit as st
import os
import json
import asyncio
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Load environment
load_dotenv()

# Page config
st.set_page_config(
    page_title="Lead Processor",
    page_icon="🎯",
    layout="wide"
)

# Title
st.title("🎯 Lead Processor Agent")
st.markdown("---")


def parse_nested_json(data):
    """Parse nested JSON strings."""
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
    return data


@st.cache_resource
def get_supabase_client():
    """Get Supabase client."""
    supabase_url = os.getenv('SUPABASE_URL')
    supabase_key = os.getenv('SUPABASE_SERVICE_KEY')
    return create_client(supabase_url, supabase_key)


def fetch_categories(assistant_id):
    """Fetch categories for assistant."""
    client = get_supabase_client()
    response = client.table("lead_config")\
        .select("category")\
        .eq("assistant_id", assistant_id)\
        .execute()
    
    if response.data:
        return [item.get('category') for item in response.data if item.get('category')]
    return []


def fetch_sessions(assistant_id):
    """Fetch all sessions for assistant."""
    client = get_supabase_client()
    response = client.table("session_history")\
        .select("session_id, status, message_count, created_at, last_activity")\
        .eq("assistant_id", assistant_id)\
        .order("last_activity", desc=True)\
        .execute()
    
    return response.data if response.data else []


def fetch_conversation(session_id, assistant_id):
    """Fetch conversation for a session."""
    client = get_supabase_client()
    response = client.table("session_history")\
        .select("session_id, conversation_history, status, message_count")\
        .eq("session_id", session_id)\
        .eq("assistant_id", assistant_id)\
        .execute()
    
    if response.data and len(response.data) > 0:
        session_data = response.data[0]
        conversation_history = session_data.get('conversation_history', [])
        conversation_history = parse_nested_json(conversation_history)
        
        return {
            "session_id": session_id,
            "conversation_history": conversation_history,
            "message_count": len(conversation_history),
            "status": session_data.get('status')
        }
    return None


async def process_with_agent_async(session_id, assistant_id):
    """Process session with ADK agent (async)."""
    # Add current directory to path for imports
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    
    from agent import root_agent
    
    # Create session service
    session_service = InMemorySessionService()
    
    # Create runner
    runner = Runner(
        agent=root_agent,
        app_name="LeadProcessorStreamlit",
        session_service=session_service
    )
    
    # Create session (await if it's async)
    user_id = f"streamlit_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    try:
        # Try async first
        adk_session = await session_service.create_session(
            app_name="LeadProcessorStreamlit",
            user_id=user_id,
            state={"assistant_id": assistant_id}
        )
    except TypeError:
        # If not async, call directly
        adk_session = session_service.create_session(
            app_name="LeadProcessorStreamlit",
            user_id=user_id,
            state={"assistant_id": assistant_id}
        )
    
    # Create message
    message = types.Content(
        role="user",
        parts=[types.Part(text=f"Process lead for session_id: {session_id}")]
    )
    
    # Run agent asynchronously
    final_response = None
    async for event in runner.run_async(
        user_id=user_id,
        session_id=adk_session.id,
        new_message=message
    ):
        if event.is_final_response():
            if event.content and event.content.parts:
                final_response = event.content.parts[0].text
    
    # Get final state (await if async)
    try:
        final_session = await session_service.get_session(
            app_name="LeadProcessorStreamlit",
            user_id=user_id,
            session_id=adk_session.id
        )
    except TypeError:
        final_session = session_service.get_session(
            app_name="LeadProcessorStreamlit",
            user_id=user_id,
            session_id=adk_session.id
        )
    
    return {
        "backend_sent": final_session.state.get("backend_sent", False),
        "payload": final_session.state.get("last_payload"),
        "response": final_response
    }


def process_with_agent(session_id, assistant_id):
    """Synchronous wrapper for async agent processing."""
    return asyncio.run(process_with_agent_async(session_id, assistant_id))


# Sidebar - Assistant ID Input
st.sidebar.header("⚙️ Configuration")
assistant_id = st.sidebar.text_input(
    "Assistant ID",
    value="ce145d29-7908-47ab-99c6-5ee136bb5a52",
    help="Enter the assistant ID to fetch sessions"
)

# Initialize session state
if 'selected_session' not in st.session_state:
    st.session_state.selected_session = None
if 'conversation_data' not in st.session_state:
    st.session_state.conversation_data = None
if 'categories' not in st.session_state:
    st.session_state.categories = None

# Fetch data button
if st.sidebar.button("🔄 Fetch Data", type="primary"):
    with st.spinner("Fetching categories and sessions..."):
        st.session_state.categories = fetch_categories(assistant_id)
        st.session_state.sessions = fetch_sessions(assistant_id)
        st.success(f"✅ Found {len(st.session_state.categories)} categories and {len(st.session_state.sessions)} sessions")

# Display categories
if st.session_state.categories:
    st.sidebar.markdown("---")
    st.sidebar.subheader("📋 Categories")
    for cat in st.session_state.categories:
        st.sidebar.markdown(f"- {cat}")

# Main content
col1, col2 = st.columns([1, 2])

# Column 1: Sessions List
with col1:
    st.subheader("📝 Sessions")
    
    if 'sessions' in st.session_state and st.session_state.sessions:
        for idx, session in enumerate(st.session_state.sessions):
            session_id = session['session_id']
            status = session.get('status', 'unknown')
            message_count = session.get('message_count', 0)
            last_activity = session.get('last_activity', 'N/A')
            
            # Create button for each session
            if st.button(
                f"📌 {session_id[:8]}... ({message_count} msgs)",
                key=f"session_{idx}",
                help=f"Status: {status}\nLast Activity: {last_activity}"
            ):
                st.session_state.selected_session = session_id
                with st.spinner("Loading conversation..."):
                    st.session_state.conversation_data = fetch_conversation(session_id, assistant_id)
    else:
        st.info("👆 Click 'Fetch Data' to load sessions")

# Column 2: Conversation & Processing
with col2:
    if st.session_state.selected_session and st.session_state.conversation_data:
        st.subheader(f"💬 Conversation: {st.session_state.selected_session[:16]}...")
        
        conv_data = st.session_state.conversation_data
        conversation = conv_data.get('conversation_history', [])
        
        # Display conversation
        st.markdown("---")
        for idx, msg in enumerate(conversation):
            if isinstance(msg, dict):
                role = msg.get('role', 'unknown')
                content = msg.get('content', '')
                timestamp = msg.get('timestamp', '')
                
                if role == 'user':
                    st.markdown(f"**👤 User** _{timestamp}_")
                    st.info(content)
                elif role == 'assistant':
                    st.markdown(f"**🤖 Assistant** _{timestamp}_")
                    st.success(content)
                else:
                    st.markdown(f"**{role}** _{timestamp}_")
                    st.text(content)
        
        st.markdown("---")
        
        # Process button
        col_a, col_b = st.columns(2)
        
        with col_a:
            if st.button("🚀 Generate Payload", type="primary", use_container_width=True):
                with st.spinner("Processing with AI agent..."):
                    result = process_with_agent(st.session_state.selected_session, assistant_id)
                    st.session_state.processing_result = result
        
        with col_b:
            if st.button("📤 Send to Backend", type="secondary", use_container_width=True):
                if 'processing_result' in st.session_state and st.session_state.processing_result.get('payload'):
                    st.info("Payload will be sent to backend (already sent during processing)")
                else:
                    st.warning("Generate payload first!")
        
        # Display result
        if 'processing_result' in st.session_state:
            result = st.session_state.processing_result
            
            st.markdown("---")
            st.subheader("📊 Processing Result")
            
            if result.get('backend_sent'):
                st.success("✅ Payload sent to backend successfully!")
            else:
                st.warning("⚠️ Payload not sent to backend")
            
            if result.get('payload'):
                st.json(result['payload'])
            
            if result.get('response'):
                with st.expander("🤖 Agent Response"):
                    st.text(result['response'])
    
    else:
        st.info("👈 Select a session from the list to view conversation")

# Footer
st.markdown("---")
st.caption("🎯 Lead Processor Agent | Powered by Google ADK & Supabase")
