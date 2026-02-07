# AI Booking Assistant

A voice-optimized AI booking assistant built with **Google ADK (Agent Development Kit)** and **Gemini 2.5 Flash**. This single-agent system orchestrates multiple booking tools for fast, natural conversation.

## 🚀 Features

- **Google ADK Integration**: Built on Google's Agent Development Kit with LlmAgent pattern
- **Gemini 2.5 Flash**: Powered by Google's latest Gemini model
- **Voice-Optimized**: Fast, concise responses perfect for voice assistants
- **Single Agent Architecture**: One intelligent agent orchestrating multiple tools
- **Session Management**: Maintains conversation context across interactions
- **Parallel Processing**: Batch operations for 60-70% faster performance
- **Streamlit UI**: Beautiful, emoji-rich interface

## 📋 Prerequisites

- Python 3.8+
- Google API Key (for Gemini)
- Backend API endpoints (appointment and user services)

## 🛠️ Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and configure:
```bash
cp .env.example .env
```

4. Edit `.env` with your credentials:
```env
GOOGLE_API_KEY=your_google_api_key_here
ASSISTANT_ID=your_assistant_id_here
APPOINTMENT_BACKEND_URL=https://your-appointment-backend.com
USER_BACKEND_URL=https://your-user-backend.com
```

## 🎯 Usage

### Run the Streamlit App

```bash
streamlit run streamlit_app.py
```

### Use as a Module

```python
from agent import process_user_query

response = process_user_query("Check availability for tomorrow")
print(response)
```

## 📁 Project Structure

```
.
├── agent.py              # Main agent with Google ADK LlmAgent
├── tools.py              # Booking tools (check, book, cancel, reschedule, list)
├── config.py             # Configuration and environment variables
├── session_manager.py    # Session and context management
├── prompt_voice.py       # Voice-optimized system prompt
├── streamlit_app.py      # Streamlit UI
├── utils.py              # Utility functions
├── .env.example          # Environment variables template
└── README.md             # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Google API key for Gemini | Required |
| `DEFAULT_MODEL` | Gemini model to use | `gemini-2.5-flash` |
| `DEFAULT_TEMPERATURE` | Model temperature | `0.3` |
| `ASSISTANT_ID` | Your assistant ID | Required |
| `DEFAULT_DURATION_MINUTES` | Default appointment duration | `30` |
| `DEFAULT_TIMEZONE` | Default timezone | `Asia/Kolkata` |
| `APPOINTMENT_BACKEND_URL` | Appointment API endpoint | Required |
| `USER_BACKEND_URL` | User API endpoint | Required |

## 🤖 Available Tools

1. **check_availability_fn**: Check available time slots
2. **book_appointment_fn**: Book a new appointment
3. **cancel_appointment_fn**: Cancel an existing appointment
4. **reschedule_appointment_fn**: Reschedule an appointment
5. **list_appointments_fn**: List user appointments
6. **batch_availability_check**: Check multiple dates in parallel (60-70% faster)
7. **comprehensive_booking_overview**: Complete booking overview in one call (70-80% faster)

## 💡 Example Queries

- "Check availability for tomorrow"
- "Book me for tomorrow at 2 PM"
- "Show my appointments"
- "Cancel my appointment"
- "Reschedule to Friday at 3 PM"
- "What slots are available this week?"

## 🎨 Features

### Voice-Optimized Responses
- Short, clear sentences
- Natural speech patterns
- Grouped time slots (morning, afternoon, evening)
- UTC to local timezone conversion

### Parallel Processing
- Batch availability checks for multiple dates
- Comprehensive overview combining multiple operations
- 60-80% performance improvement

### Session Management
- Per-session conversation history
- Context-aware responses
- Pending booking management
- Appointment tracking

## 🔒 Security

- Environment variables for sensitive data
- Input validation for all user inputs
- Email and phone number validation
- Business hours validation
- Conflict detection before booking

## 📝 License

MIT License

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Support

For issues and questions, please open an issue on GitHub.
