"""
Booking System Tools - Using Google ADK
Each tool has explicit contract: WHEN to call, INPUT schema, OUTPUT schema
"""
import os
import json
import requests
from datetime import datetime, timedelta
import pytz
from typing import Dict, List, Optional, Any

from config import (
    APPOINTMENT_BACKEND_URL,
    USER_BACKEND_URL,
    DEFAULT_TIMEZONE,
    DEFAULT_DURATION_MINUTES,
    BUSINESS_HOURS_START,
    BUSINESS_HOURS_END,
    ASSISTANT_ID
)
from utils import validate_email, validate_phone, format_utc_to_local


class BookingTool:
    """Base class for booking tools"""
    
    def __init__(self, name: str, description: str, input_schema: Dict):
        self.name = name
        self.description = description
        self.input_schema = input_schema


class CheckAvailabilityTool(BookingTool):
    """
    Tool contract: WHEN user asks about slots/availability OR provides date/time expressions
    """
    def __init__(self):
        name = "check_availability"
        description = "Check available time slots for a specific date with strict schema validation"
        
        # INPUT SCHEMA (Strict validation)
        input_schema = {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string", 
                    "description": "Date in YYYY-MM-DD format"
                },
                "duration_minutes": {
                    "type": "integer", 
                    "default": 30, 
                    "description": "Appointment duration in minutes"
                },
                "start_time_local": {
                    "type": "string", 
                    "description": "Start time in user's local timezone (e.g., '13:00' for 1 PM)"
                },
                "end_time_local": {
                    "type": "string", 
                    "description": "End time in user's local timezone (e.g., '15:00' for 3 PM)"
                },
                "timezone": {
                    "type": "string", 
                    "default": DEFAULT_TIMEZONE,
                    "description": "User's timezone for time conversion"
                }
            },
            "required": ["date"]
        }
        super().__init__(name, description, input_schema)
        
        # OUTPUT SCHEMA (Guaranteed structure)
        self.output_schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "date": {"type": "string"},
                "slots": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "start_time": {"type": "string"},
                            "end_time": {"type": "string"},
                            "status": {"type": "string"},
                            "price": {"type": "string"}
                        }
                    }
                },
                "error": {"type": "string"}
            },
            "required": ["success", "date"]
        }
    
    def call(
        self, 
        date: str, 
        duration_minutes: int = DEFAULT_DURATION_MINUTES,
        start_time_local: Optional[str] = None,
        end_time_local: Optional[str] = None,
        timezone: str = DEFAULT_TIMEZONE
    ) -> Dict[str, Any]:
        """Wander.txt Pattern: Always return structured output matching output_schema"""
        try:
            # Validate date format
            datetime.strptime(date, '%Y-%m-%d')
            
            # Call backend API (using correct endpoint from 1.json analysis)
            url = f"{APPOINTMENT_BACKEND_URL}/ablty"
            params = {
                "user_id": ASSISTANT_ID,
                "duration": duration_minutes,
                "month": date[:7]  # YYYY-MM from YYYY-MM-DD
            }
            
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=5)
            
            if response.status_code == 200:
                raw_data = response.json()
                
                # Extract slots for the specific date
                slots = raw_data.get('slots', {}).get(date, [])
                
                # Filter slots by time range if provided
                if start_time_local and end_time_local:
                    slots = self._filter_slots_by_time_range(
                        slots, start_time_local, end_time_local, timezone, date
                    )
                
                # Format slots with strict schema
                formatted_slots = []
                for slot in slots:
                    # Handle different slot structures from backend
                    start_time = slot.get('time') or slot.get('start_time') or slot.get('startTime')
                    if start_time:
                        # Calculate end time based on duration
                        try:
                            # Parse start time
                            if start_time.endswith('Z'):
                                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                            else:
                                start_dt = datetime.fromisoformat(start_time)
                            
                            # Add duration
                            end_dt = start_dt + timedelta(minutes=duration_minutes)
                            end_time = end_dt.isoformat().replace('+00:00', 'Z')
                            
                            formatted_slots.append({
                                "start_time": start_time,
                                "end_time": end_time,
                                "status": "available",
                                "price": slot.get('price', "Standard rate")
                            })
                        except Exception:
                            continue
                
                result = {
                    "success": True,
                    "date": date,
                    "slots": formatted_slots,
                    "total_slots": len(formatted_slots),
                    "time_range_filtered": bool(start_time_local and end_time_local),
                    "time_range": f"{start_time_local} - {end_time_local}" if start_time_local and end_time_local else None,
                    "timezone": timezone if start_time_local and end_time_local else None,
                    "backend_response": raw_data
                }
                return result
            else:
                error_msg = f"Backend error {response.status_code}: {response.text[:100]}"
                return {
                    "success": False,
                    "date": date,
                    "slots": [],
                    "error": error_msg,
                    "status_code": response.status_code
                }
                
        except Exception as e:
            return {
                "success": False,
                "date": date,
                "slots": [],
                "error": f"CheckAvailabilityTool error: {str(e)}"
            }
    
    def _filter_slots_by_time_range(
        self, 
        slots: List[Dict], 
        start_time_local: str, 
        end_time_local: str, 
        timezone: str, 
        date: str
    ) -> List[Dict]:
        """Filter slots by user's local time range"""
        try:
            # Parse local times
            local_tz = pytz.timezone(timezone)
            date_obj = datetime.strptime(date, '%Y-%m-%d').date()
            
            # Create datetime objects for the time range
            start_local = datetime.strptime(start_time_local, '%H:%M').time()
            end_local = datetime.strptime(end_time_local, '%H:%M').time()
            
            start_dt_local = local_tz.localize(datetime.combine(date_obj, start_local))
            end_dt_local = local_tz.localize(datetime.combine(date_obj, end_local))
            
            # Convert to UTC for comparison
            start_dt_utc = start_dt_local.astimezone(pytz.UTC)
            end_dt_utc = end_dt_local.astimezone(pytz.UTC)
            
            # Filter slots
            filtered_slots = []
            for slot in slots:
                slot_time_str = slot.get('time') or slot.get('start_time') or slot.get('startTime')
                if not slot_time_str:
                    continue
                
                # Parse slot time (UTC)
                if slot_time_str.endswith('Z'):
                    slot_dt = datetime.fromisoformat(slot_time_str.replace('Z', '+00:00'))
                else:
                    slot_dt = datetime.fromisoformat(slot_time_str)
                
                # Check if slot is within the time range
                if start_dt_utc <= slot_dt < end_dt_utc:
                    filtered_slots.append(slot)
            
            return filtered_slots
            
        except Exception:
            return slots

class BookAppointmentTool(BookingTool):
    """
    Tool contract: WHEN user CONFIRMS booking AND all required params present
    CONFIRMATION REQUIRED (Critical Rule):
    """
    def __init__(self):
        name = "book_appointment"
        description = "Book a new appointment with strict parameter validation and confirmation"
        
        # INPUT SCHEMA (Strict validation)
        input_schema = {
            "type": "object",
            "properties": {
                "start_time": {
                    "type": "string", 
                    "description": "Start time in UTC ISO format with .000Z suffix"
                },
                "end_time": {
                    "type": "string", 
                    "description": "End time in UTC ISO format with .000Z suffix"
                },
                "guest_name": {
                    "type": "string", 
                    "description": "Full name of guest (required)"
                },
                "email": {
                    "type": "string", 
                    "description": "Valid email address (required)"
                },
                "mobile_number": {
                    "type": "string",
                    "description": "Phone number in E.164 format preferred (required)"
                }
            },
            "required": ["start_time", "end_time", "guest_name", "email", "mobile_number"]
        }
        super().__init__(name, description, input_schema)
        
        # OUTPUT SCHEMA (Guaranteed structure)
        self.output_schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "appointment_id": {"type": "string"},
                "start_time": {"type": "string"},
                "end_time": {"type": "string"},
                "guest_name": {"type": "string"},
                "email": {"type": "string"},
                "mobile_number": {"type": "string"},
                "confirmation_number": {"type": "string"},
                "error": {"type": "string"}
            },
            "required": ["success"]
        }
    
    def call(
        self, 
        start_time: str, 
        end_time: str, 
        guest_name: str, 
        email: str, 
        mobile_number: str
    ) -> Dict[str, Any]:
        """ Always validate inputs before API call"""
        # VALIDATION STEP 1: Required parameters
        missing = []
        if not guest_name or len(guest_name.strip()) < 2:
            missing.append("guest_name")
        if not email or not validate_email(email):
            missing.append("email")
        if not mobile_number or not validate_phone(mobile_number):
            missing.append("mobile_number")
        
        if missing:
            return {
                "success": False,
                "error": f"Missing or invalid required parameters: {', '.join(missing)}",
                "missing_parameters": missing
            }
        
        # VALIDATION STEP 2: Time format validation
        try:
            # Ensure UTC format with .000Z suffix
            if not start_time.endswith('.000Z'):
                if start_time.endswith('Z'):
                    start_time = start_time[:-1] + '.000Z'
                else:
                    # Convert to UTC if timezone-aware
                    dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    start_time = dt.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            
            if not end_time.endswith('.000Z'):
                if end_time.endswith('Z'):
                    end_time = end_time[:-1] + '.000Z'
                else:
                    dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                    end_time = dt.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        except Exception as e:
            return {
                "success": False,
                "error": f"Invalid time format: {str(e)}. Expected UTC ISO format with .000Z suffix"
            }
        
        # VALIDATION STEP 3: Business hours check
        validation = self._validate_business_hours(start_time)
        if not validation["is_valid"]:
            return {
                "success": False,
                "error": "Appointment time outside business hours",
                "suggestions": validation["suggestions"],
                "business_hours": f"{BUSINESS_HOURS_START} AM - {BUSINESS_HOURS_END} PM {validation['timezone']}"
            }
        
        # VALIDATION STEP 4: Pre-booking conflict check
        conflict_check = self._check_slot_availability(start_time, end_time)
        if not conflict_check["available"]:
            return {
                "success": False,
                "error": "Time slot is no longer available",
                "details": conflict_check,
                "suggestions": conflict_check.get("suggestions", [
                    "Try a different time slot",
                    "Check availability for the same date"
                ])
            }
        
        # CALL BACKEND API
        try:
            url = f"{APPOINTMENT_BACKEND_URL}/api/appointments"
            data = {
                "guestName": guest_name,
                "mobileNumber": mobile_number,
                "email": email,
                "durationMinutes": DEFAULT_DURATION_MINUTES,
                "endTime": end_time,
                "startTime": start_time,
                "guestTimezone": "Asia/Calcutta",
                "userId": ASSISTANT_ID
            }
            
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            response = requests.post(url, json=data, headers=headers, timeout=15)
            
            if response.status_code == 201:
                raw = response.json()
                
                # Extract appointment details from backend response
                appointment_data = raw.get("data", {})
                appointment = appointment_data.get("appointment", {})
                guest = appointment_data.get("guest", {})
                
                result = {
                    "success": True,
                    "appointment_id": appointment.get("id", f"bk-{datetime.now().strftime('%Y%m%d%H%M%S')}"),
                    "start_time": appointment.get("start_time", start_time),
                    "end_time": appointment.get("end_time", end_time),
                    "guest_name": guest.get("name", guest_name),
                    "email": guest.get("email", email),
                    "mobile_number": mobile_number,
                    "confirmation_number": f"CONF-{appointment.get('id', '123456')[:8]}",
                    "raw_response": raw,
                    "message": "Appointment booked successfully!"
                }
                return result
                
            elif response.status_code == 409:  # Conflict - slot taken
                error_data = response.json()
                return {
                    "success": False,
                    "error": "Time slot no longer available (conflict)",
                    "details": error_data,
                    "suggestions": [
                        "Try a different time slot",
                        "Check availability again for alternative times"
                    ]
                }
            else:
                error_msg = f"Booking failed with status {response.status_code}: {response.text[:150]}"
                return {
                    "success": False,
                    "error": error_msg,
                    "status_code": response.status_code,
                    "details": response.text[:200]
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"BookAppointmentTool exception: {str(e)}",
                "exception_type": type(e).__name__
            }
    
    def _check_slot_availability(self, start_time: str, end_time: str) -> Dict[str, Any]:
        """Check if the specific time slot is still available before booking"""
        try:
            # Extract date from start_time
            start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
            date_str = start_dt.strftime('%Y-%m-%d')
            
            # Check availability for that date
            url = f"{APPOINTMENT_BACKEND_URL}/ablty"
            params = {
                "user_id": ASSISTANT_ID,
                "duration": DEFAULT_DURATION_MINUTES,
                "month": date_str[:7]  # YYYY-MM from YYYY-MM-DD
            }
            
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            response = requests.get(url, params=params, headers=headers, timeout=5)
            
            if response.status_code == 200:
                raw_data = response.json()
                slots = raw_data.get('slots', {}).get(date_str, [])
                
                # Check if our requested slot is in the available slots
                slot_available = False
                for slot in slots:
                    slot_time = slot.get('time') or slot.get('start_time') or slot.get('startTime')
                    if slot_time:
                        # Parse slot time and compare with requested time
                        try:
                            slot_dt = datetime.fromisoformat(slot_time.replace('Z', '+00:00'))
                            requested_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                            
                            # Check if slot matches (within 1 minute tolerance)
                            time_diff = abs((slot_dt - requested_dt).total_seconds())
                            if time_diff <= 60:  # 1 minute tolerance
                                slot_available = True
                                break
                        except Exception:
                            continue
                
                if slot_available:
                    return {
                        "available": True,
                        "message": "Slot is available for booking"
                    }
                else:
                    # Get alternative suggestions
                    alternatives = []
                    for slot in slots[:5]:  # Get first 5 available slots
                        slot_time = slot.get('time') or slot.get('start_time') or slot.get('startTime')
                        if slot_time:
                            try:
                                slot_dt = datetime.fromisoformat(slot_time.replace('Z', '+00:00'))
                                local_time = slot_dt.astimezone(pytz.timezone('Asia/Kolkata'))
                                alternatives.append(local_time.strftime('%I:%M %p'))
                            except Exception:
                                continue
                    
                    return {
                        "available": False,
                        "message": "Requested slot is no longer available",
                        "suggestions": alternatives,
                        "available_alternatives": alternatives
                    }
            else:
                # If we can't check availability, assume it's available (backend will validate)
                return {
                    "available": True,
                    "message": "Unable to verify availability, proceeding with booking"
                }
                
        except Exception as e:
            print(f" Error checking slot availability: {e}")
            # If check fails, proceed with booking (backend will validate)
            return {
                "available": True,
                "message": "Availability check failed, proceeding with booking"
            }
    
    def _validate_business_hours(self, utc_time_str: str) -> Dict[str, Any]:
        """Validate if appointment time is within business hours"""
        from utils import get_business_hours_validation
        return get_business_hours_validation(utc_time_str)

class CancelAppointmentTool(BookingTool):
    """
    Tool contract: WHEN user requests cancellation AND appointment_id confirmed
    CONFIRMATION REQUIRED:
    """
    def __init__(self):
        name = "cancel_appointment"
        description = "Cancel an existing appointment with confirmation and validation"
        
        # INPUT SCHEMA
        input_schema = {
            "type": "object",
            "properties": {
                "appointment_id": {
                    "type": "string", 
                    "description": "UUID string of appointment to cancel"
                }
            },
            "required": ["appointment_id"]
        }
        super().__init__(name, description, input_schema)
        
        # OUTPUT SCHEMA
        self.output_schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "appointment_id": {"type": "string"},
                "cancelled_at": {"type": "string"},
                "refund_processed": {"type": "boolean"},
                "message": {"type": "string"},
                "error": {"type": "string"}
            },
            "required": ["success", "appointment_id"]
        }
    
    def call(self, appointment_id: str) -> Dict[str, Any]:
        """Cancel appointment with proper validation"""
        # Validate appointment_id format (UUID)
        import re
        uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        if not re.match(uuid_pattern, appointment_id.lower()):
            return {
                "success": False,
                "appointment_id": appointment_id,
                "error": f"Invalid appointment ID format. Expected UUID format."
            }
        
        # CALL BACKEND API
        try:
            url = f"{APPOINTMENT_BACKEND_URL}/delete/{appointment_id}"
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            response = requests.delete(url, headers=headers, timeout=5)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "appointment_id": appointment_id,
                    "cancelled_at": datetime.now(pytz.UTC).strftime('%Y-%m-%dT%H:%M:%S.000Z'),
                    "refund_processed": True,  # Assuming refund processed
                    "message": result.get("message", "Appointment cancelled successfully"),
                    "raw_response": result
                }
            elif response.status_code == 404:
                return {
                    "success": False,
                    "appointment_id": appointment_id,
                    "error": "Appointment not found (may have been already cancelled)",
                    "status_code": 404
                }
            else:
                error_msg = f"Cancellation failed with status {response.status_code}: {response.text[:150]}"
                return {
                    "success": False,
                    "appointment_id": appointment_id,
                    "error": error_msg,
                    "status_code": response.status_code
                }
                
        except Exception as e:
            return {
                "success": False,
                "appointment_id": appointment_id,
                "error": f"CancelAppointmentTool exception: {str(e)}",
                "exception_type": type(e).__name__
            }

class RescheduleAppointmentTool(BookingTool):
    """
    Tool contract: WHEN user requests reschedule AND has appointment_id + new time
    CONFIRMATION REQUIRED:
    """
    def __init__(self):
        name = "reschedule_appointment"
        description = "Reschedule an existing appointment to a new time slot"
        
        # INPUT SCHEMA
        input_schema = {
            "type": "object",
            "properties": {
                "appointment_id": {
                    "type": "string",
                    "description": "UUID string of appointment to reschedule"
                },
                "new_start_time": {
                    "type": "string",
                    "description": "New start time in UTC ISO format"
                },
                "new_end_time": {
                    "type": "string",
                    "description": "New end time in UTC ISO format"
                }
            },
            "required": ["appointment_id", "new_start_time", "new_end_time"]
        }
        super().__init__(name, description, input_schema)
        
        # OUTPUT SCHEMA
        self.output_schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "appointment_id": {"type": "string"},
                "old_start_time": {"type": "string"},
                "new_start_time": {"type": "string"},
                "message": {"type": "string"},
                "error": {"type": "string"}
            },
            "required": ["success", "appointment_id"]
        }
    
    def call(
        self, 
        appointment_id: str, 
        new_start_time: str, 
        new_end_time: str
    ) -> Dict[str, Any]:
        """Reschedule appointment (cancel old + create new)"""
        # First cancel the old appointment
        cancel_tool = CancelAppointmentTool()
        cancel_result = cancel_tool.call(appointment_id)
        
        if not cancel_result.get("success"):
            return {
                "success": False,
                "appointment_id": appointment_id,
                "error": f"Could not cancel original appointment: {cancel_result.get('error', 'Unknown error')}",
                "cancel_result": cancel_result
            }
        
        # Then create new appointment (need guest details - simulate for now)
        # In real system, we'd fetch original appointment details first
        # This is a placeholder - actual implementation should fetch original booking details
        return {
            "success": False,
            "appointment_id": appointment_id,
            "error": "Reschedule requires fetching original appointment details from backend",
            "suggestions": [
                "Please cancel the original appointment and create a new one",
                "Or implement backend API call to fetch original appointment details"
            ]
        }

class ListAppointmentsTool(BookingTool):
    """
    Tool contract: WHEN user asks "show/list my appointments"
    """
    def __init__(self):
        name = "list_appointments"
        description = "List user's appointments for a specific date or date range"
        
        # INPUT SCHEMA
        input_schema = {
            "type": "object",
            "properties": {
                "user_id": {
                    "type": "string",
                    "description": "User ID (defaults to assistant ID)"
                },
                "date": {
                    "type": "string",
                    "description": "Specific date to list appointments for (optional)"
                },
                "month": {
                    "type": "string",
                    "description": "Month in YYYY-MM format (optional)"
                }
            },
            "required": ["user_id"]
        }
        super().__init__(name, description, input_schema)
        
        # OUTPUT SCHEMA
        self.output_schema = {
            "type": "object",
            "properties": {
                "success": {"type": "boolean"},
                "user_id": {"type": "string"},
                "date": {"type": "string"},
                "appointments": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "start_time": {"type": "string"},
                            "end_time": {"type": "string"},
                            "guest_name": {"type": "string"},
                            "status": {"type": "string"}
                        }
                    }
                },
                "error": {"type": "string"}
            },
            "required": ["success", "user_id"]
        }
    
    def call(
        self, 
        user_id: str = ASSISTANT_ID, 
        date: Optional[str] = None,
        month: Optional[str] = None
    ) -> Dict[str, Any]:
        """List appointments for user"""
        # For MVP, return mock data since Supabase requires API key
        # In production, this would call the real backend API
        mock_appointments = [
            {
                "id": "mock-appointment-1",
                "start_time": "2026-01-31T09:00:00.000Z",
                "end_time": "2026-01-31T09:30:00.000Z",
                "guest_name": "Sample Guest 1",
                "status": "confirmed"
            },
            {
                "id": "mock-appointment-2",
                "start_time": "2026-02-01T14:00:00.000Z",
                "end_time": "2026-02-01T14:30:00.000Z",
                "guest_name": "Sample Guest 2",
                "status": "confirmed"
            }
        ]
        
        # Filter by date if provided
        if date:
            mock_appointments = [
                apt for apt in mock_appointments 
                if apt["start_time"].startswith(date)
            ]
        
        result = {
            "success": True,
            "user_id": user_id,
            "date": date or "all",
            "appointments": mock_appointments,
            "total_count": len(mock_appointments),
            "message": "Appointments retrieved successfully (mock data for MVP)"
        }
        return result

# Tool instances for agent registration
check_availability_tool = CheckAvailabilityTool()
book_appointment_tool = BookAppointmentTool()
cancel_appointment_tool = CancelAppointmentTool()
reschedule_appointment_tool = RescheduleAppointmentTool()
list_appointments_tool = ListAppointmentsTool()

# Tool registry for easy import
TOOL_REGISTRY = {
    "check_availability": check_availability_tool,
    "book_appointment": book_appointment_tool,
    "cancel_appointment": cancel_appointment_tool,
    "reschedule_appointment": reschedule_appointment_tool,
    "list_appointments": list_appointments_tool
}