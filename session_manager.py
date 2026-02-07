"""
Session Manager for Single Agent Pipeline

"""
import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

class SessionManager:
    
    
    def __init__(self, session_dir: Optional[str] = None):
        """Initialize session manager.

        Stores separate context per `session_id`.
        - Same `session_id` => history remembered
        - New `session_id` => fresh history
        """
        self.session_dir = Path(session_dir) if session_dir else (Path(__file__).parent / "sessions")
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self._contexts: Dict[str, Dict[str, Any]] = {}

    def _session_file(self, session_id: str) -> Path:
        safe = "".join(c for c in (session_id or "default") if c.isalnum() or c in ("-", "_"))
        return self.session_dir / f"session_{safe}.json"

    def _default_context(self) -> Dict[str, Any]:
        return {
            "user_id": os.getenv("DEFAULT_USER_ID", "default-user"),
            "conversation_history": [],
            "active_booking": None,
            "pending_booking": None,
            "appointments": [],
            "preferences": {
                "preferred_times": ["09:00", "14:00"],
                "preferred_days": ["Tuesday", "Thursday"],
                "communication_channels": ["email", "sms"],
            },
            "last_interaction": None,
        }

    def _load_session(self, session_id: str) -> Dict[str, Any]:
        path = self._session_file(session_id)
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return self._default_context()
    
    def _get_context(self, session_id: str) -> Dict[str, Any]:
        if session_id not in self._contexts:
            self._contexts[session_id] = self._load_session(session_id)
        return self._contexts[session_id]

    def _save_session(self, session_id: str):
        try:
            ctx = self._get_context(session_id)
            self._session_file(session_id).write_text(
                json.dumps(ctx, indent=2, default=str),
                encoding="utf-8",
            )
        except Exception:
            pass
    
    def update_context(self, session_id: str, user_query: str, agent_response: str, tool_calls: Optional[List[Dict]] = None):
        """Wander.txt Pattern: Maintain full context for tool orchestration"""
        ctx = self._get_context(session_id)
        # Update last interaction timestamp
        ctx["last_interaction"] = datetime.now().isoformat()
        
        # Add to conversation history
        ctx["conversation_history"].append({
            "timestamp": datetime.now().isoformat(),
            "user_query": user_query,
            "agent_response": agent_response,
            "tool_calls": tool_calls or []
        })
        
        # Trim history to last 50 exchanges (keeps full chat context while bounding memory)
        if len(ctx["conversation_history"]) > 50:
            ctx["conversation_history"] = ctx["conversation_history"][-50:]
        
        self._save_session(session_id)
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID based on timestamp"""
        return f"SES-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    
    def get_booking_context(self, session_id: str) -> Dict[str, Any]:
        """Wander.txt Pattern: Provide context for tool decisions"""
        ctx = self._get_context(session_id)
        return {
            "user_id": ctx["user_id"],
            "recent_queries": [h["user_query"] for h in ctx["conversation_history"][-3:]],
            "active_booking": ctx["active_booking"],
            "appointments": ctx["appointments"],
            "preferences": ctx["preferences"],
            "last_interaction": ctx["last_interaction"],
        }
    
    def add_appointment(self, session_id: str, appointment_data: Dict[str, Any]) -> str:
        """Add appointment to session and return appointment_id"""
        ctx = self._get_context(session_id)
        appointment_id = appointment_data.get('id') or f"test-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        appointment_record = {
            "id": appointment_id,
            "created_at": datetime.now().isoformat(),
            "data": appointment_data,
            "guest_name": appointment_data.get('guest_name', 'Unknown'),
            "guest_email": appointment_data.get('guest_email', ''),
            "start_time": appointment_data.get('start_time', ''),
            "end_time": appointment_data.get('end_time', ''),
            "status": "active"
        }
        
        ctx["appointments"].append(appointment_record)
        self._save_session(session_id)
        
        return appointment_id
    
    def get_appointment_by_id(self, session_id: str, appointment_id: str) -> Optional[Dict[str, Any]]:
        """Get appointment details by ID"""
        ctx = self._get_context(session_id)
        for apt in ctx["appointments"]:
            if apt.get('id') == appointment_id:
                return apt
        return None
    
    def update_appointment_status(self, session_id: str, appointment_id: str, status: str):
        """Update appointment status"""
        ctx = self._get_context(session_id)
        for apt in ctx["appointments"]:
            if apt.get('id') == appointment_id:
                apt['status'] = status
                apt['updated_at'] = datetime.now().isoformat()
                self._save_session(session_id)
                return True
        return False
    
    def get_all_appointments(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all appointments in session"""
        ctx = self._get_context(session_id)
        return ctx["appointments"]
    
    def set_pending_booking(self, session_id: str, booking_details: Dict):
        """Store pending booking details for confirmation"""
        ctx = self._get_context(session_id)
        ctx["pending_booking"] = booking_details
        self._save_session(session_id)
    
    def get_pending_booking(self, session_id: str) -> Optional[Dict]:
        """Retrieve pending booking details"""
        ctx = self._get_context(session_id)
        return ctx.get("pending_booking")
    
    def clear_pending_booking(self, session_id: str):
        """Clear pending booking after confirmation or cancellation"""
        ctx = self._get_context(session_id)
        ctx["pending_booking"] = None
        self._save_session(session_id)
    
    def clear_session(self, session_id: str):
        """Clear a particular chat's history/context (fresh start for that session_id)."""
        self._contexts[session_id] = self._default_context()
        try:
            path = self._session_file(session_id)
            if path.exists():
                path.unlink()
        except Exception:
            pass
        self._save_session(session_id)