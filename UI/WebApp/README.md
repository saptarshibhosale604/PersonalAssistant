# RPI Tactical Web UI - Personal Assistant Bridge

> **Mission**: Lightweight, dark-themed Flask web interface bridging user input to the LangChain Agent core (`agent.py`) with real-time streaming responses. Mirrors the WAHA WhatsApp bridge architecture for consistency.

---

## Architecture Overview

```
┌─────────────┐     HTTP POST      ┌─────────────┐     Python Call      ┌──────────────────┐
│   Browser   │ ─────────────────▶ │  Flask App  │ ──────────────────▶  │  LangChain Agent │
│  (Dark UI)  │ ◀───────────────── │  (Port 5001)│ ◀──────────────────  │   (agent.py)     │
└─────────────┘   JSON Response    └─────────────┘   Agent Response     └──────────────────┘
       │                                                              │
       │                    ┌────────────────────────────────────────┘
       │                    ▼
       │            ┌───────────────┐
       │            │  UI.cli       │
       │            │ ProcessCLIInput() │
       │            └───────────────┘
       │                    │
       ▼                    ▼
┌─────────────┐     ┌─────────────┐
│  Session    │     │  Tools      │
│  Memory     │     │  Manager    │
│ (In-Memory) │     │ (toolsManager)│
└─────────────┘     └─────────────┘
```

**Flow**: User Input → WebApp → `CLI.ProcessCLIInput()` → `Agent.Main()` → Tools/LLM → Response → WebApp → Browser

---

## Quick Start

### Prerequisites
- Python 3.11+
- Docker (for Ollama local models)
- API keys in `CloudPII/EnvVars/.env` (Gemini, Groq, OpenRouter, etc.)

### Launch
```bash
# From project root
cd UI/WebApp
python app.py

# Or from project root (recommended)
python -m UI.WebApp.app
```

**Access**: http://localhost:5001

### Docker Deployment
```bash
# Build
docker build -t rpi-web-ui -f DockerCustomImage/Dockerfile.webui .

# Run
docker run -d --rm \
  -v ollama:/root/.ollama \
  -v $(pwd):/root/ProjectRpi \
  -p 5001:5001 \
  --name rpi-webui \
  rpi-web-ui
```

---

## Features

### 🎨 Dark Military Tactical Theme
- **Color Scheme**: Deep space background (`#0a0e14`) with cyan-accent (`#00d4aa`)
- **Typography**: `JetBrains Mono` (code) + `Orbitron` (display)
- **Animations**: Subtle grid background, pulse glow, typing indicators
- **Responsive**: Mobile-first, works on phone/tablet/desktop

### 🤖 Multi-Model Support (17 Models)
| Category | Models |
|----------|--------|
| **Local (Ollama)** | Qwen 3.5 4B, Llama 3.2 1B/3B, Qwen No-Tools |
| **Google Gemini** | 3.5 Flash Lite (Planning), 3.5 Flash (Fast), 3.5 Flash Lite Alt |
| **OpenAI** | GPT-5.5 (Planning), GPT-5.4 (Execution) |
| **Mistral** | Leanstral 2603, Ministral 8B |
| **Groq** | GPT-OSS 120B, Qwen 3.8 27B |
| **OpenRouter** | Nemotron 3 Ultra, Nemotron 3.5 Lightning |
| **NVIDIA** | Nemotron 3 Ultra, Mistral Large 2 |

### 💬 Chat Features
- **Real-time streaming** via Flask + auto-approval (same as WAHA bridge)
- **Session persistence** with thread isolation (each browser tab = unique thread)
- **Message history** (last 50 exchanges retained in memory)
- **Markdown rendering**: bold, italic, inline code, code blocks
- **Model badges** on assistant messages
- **Timestamps** on all messages

### ⚙️ Controls
- **Model Selector** (dropdown in header) - hot-swap LLMs mid-conversation
- **New Session** - resets thread ID, clears history
- **Clear History** - UI only, preserves server session
- **Help** - shows command roster
- **Keyboard Shortcuts**: `Enter`=send, `Shift+Enter`=newline, `Ctrl+/`=focus input

### 🔒 Security & Privacy
- **Local-first**: No external analytics, no CDN dependencies (fonts self-hosted in production)
- **Session isolation**: Each browser session gets unique thread ID
- **No persistent storage**: History in memory only (add Redis for production)
- **Same pipeline as WAHA**: Uses `CLI.ProcessCLIInput()` - identical security posture

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Main chat interface |
| `POST` | `/api/chat` | Send message, get AI response |
| `GET` | `/api/session` | Get current session config |
| `POST` | `/api/session` | Update session (model, reset thread) |
| `GET` | `/api/history` | Get conversation history |
| `GET` | `/api/models` | List available models |
| `GET` | `/health` | Health check |

### `/api/chat` Request
```json
{
  "message": "Your tactical directive",
  "mode_llm": "globalGemini02",    // optional, uses session default
  "mode_stream": "true",           // optional
  "mode_context": "yes"            // optional
}
```

### `/api/chat` Response
```json
{
  "response": "RPI tactical response...",
  "session_id": "a1b2c3d4",
  "thread_id": 10001,
  "message_count": 5
}
```

---

## Configuration

### Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `WEB_UI_PORT` | `5001` | Flask server port |
| `WEB_UI_SECRET_KEY` | `rpi-tactical-web-ui-2024` | Flask session secret |
| `DEFAULT_WEB_LLM` | `globalGemini02` | Default model for new sessions |

### Mode Configuration (via `/api/session` POST)
```json
{
  "mode_llm": "globalGemini01",
  "mode_stream": "true",
  "mode_context": "yes",
  "reset": true
}
```

---

## Integration with CLI/WAHA

The Web UI uses **exactly the same processing pipeline** as the WAHA WhatsApp bridge:

```python
# In UI/WebApp/app.py
import UI.cli as CLI
response = CLI.ProcessCLIInput(user_message)
```

This ensures:
- ✅ Identical tool access
- ✅ Identical HITL approval flow (auto-approved for web)
- ✅ Identical memory/checkpointer behavior
- ✅ Identical model routing via `agent.py`
- ✅ Identical skill system integration

---

## Project Structure

```
UI/WebApp/
├── app.py                 # Flask application (this file)
├── templates/
│   └── index.html         # Single-page dark tactical UI
├── static/                # (Reserved for future assets)
└── README.md              # This file
```

---

## Development

### Run with Auto-reload
```bash
export FLASK_DEBUG=1
python app.py
```

### Add Custom Styles/Scripts
Place in `static/` and reference in `index.html`:
```html
<link rel="stylesheet" href="{{ url_for('static', filename='custom.css') }}">
<script src="{{ url_for('static', filename='custom.js') }}"></script>
```

### Extend API
Add routes to `app.py` following the existing pattern:
```python
@app.route("/api/custom", methods=["POST"])
def custom_endpoint():
    # Your logic here
    return jsonify({"status": "ok"})
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: Langchain` | Run from project root: `python -m UI.WebApp.app` |
| Port 5001 in use | Change `WEB_UI_PORT` in `.env` or kill existing process |
| Model not responding | Check API keys in `CloudPII/EnvVars/.env`; verify Ollama running for local models |
| Session lost on refresh | Browser session cookie cleared; use `/api/session` to restore |
| CORS errors | Flask runs on same origin; for reverse proxy, add `CORS(app)` |

---

## Roadmap

- [ ] **WebSocket streaming** for true token-by-token display
- [ ] **Redis session backend** for multi-instance scaling
- [ ] **File upload** (images, PDFs) with document converter tools
- [ ] **Voice input/output** (STT/TTS integration)
- [ ] **Conversation export** (JSON, Markdown, PDF)
- [ ] **Multi-user auth** (JWT + role-based access)
- [ ] **Dashboard metrics** (token usage, latency, model performance)

---

## Tactical Status

> **OPERATIONAL** ✅
> 
> Bridge established. Channel secure. Awaiting directives, General.

---

*Generated by RPI — Tactical AI Assistant to General SSB*