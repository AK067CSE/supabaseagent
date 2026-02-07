# Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Configure Environment

Copy the example environment file:
```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```env
# Required: Get from Google AI Studio (https://aistudio.google.com/app/apikey)
GOOGLE_API_KEY=your_google_api_key_here

# Required: Your assistant/user ID
ASSISTANT_ID=your_assistant_id_here

# Required: Your backend API endpoints
APPOINTMENT_BACKEND_URL=https://your-appointment-backend.com
USER_BACKEND_URL=https://your-user-backend.com

# Optional: Customize these if needed
DEFAULT_MODEL=gemini-2.5-flash
DEFAULT_TEMPERATURE=0.3
DEFAULT_DURATION_MINUTES=30
DEFAULT_TIMEZONE=Asia/Kolkata
```

### Step 3: Run the App

```bash
streamlit run streamlit_app.py
```

The app will open in your browser at `http://localhost:8501`

## 🎯 Try These Commands

Once the app is running, try these example queries:

1. **Check Availability**
   - "Check availability for tomorrow"
   - "What slots are available this week?"
   - "Show me morning slots for Friday"

2. **Book Appointment**
   - "Book me for tomorrow at 2 PM"
   - "I need an appointment next Tuesday at 10 AM"

3. **Manage Appointments**
   - "Show my appointments"
   - "Cancel my appointment"
   - "Reschedule to Friday at 3 PM"

## 🔧 Troubleshooting

### Import Error: "cannot import name 'check_availability_tool'"
✅ **FIXED** - The import paths have been corrected. Make sure you're running from the `appointment` directory.

### "GOOGLE_API_KEY not found"
- Make sure you created the `.env` file in the same directory as the Python files
- Copy from `.env.example`: `cp .env.example .env`
- Verify the API key is correct
- Get a new key from [Google AI Studio](https://aistudio.google.com/app/apikey)

### "ASSISTANT_ID environment variable is required"
- Add your assistant ID to the `.env` file
- This should be your user/assistant identifier from your backend

### "Backend error"
- Verify your backend URLs are correct
- Ensure your backend services are running
- Check network connectivity

## 📚 Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Explore the code in `agent.py` to understand the Google ADK integration
- Customize the prompt in `prompt_voice.py` for your use case
- Add more tools in `tools.py` as needed

## 💡 Tips

- The agent uses **Google Gemini 2.5 Flash** for fast responses
- All times are converted to your local timezone (default: Asia/Kolkata)
- Session history is maintained across conversations
- Use batch operations for checking multiple dates (60-70% faster)

## 🤝 Need Help?

- Check the [README.md](README.md) for more details
- Open an issue on GitHub
- Review the code comments for implementation details
