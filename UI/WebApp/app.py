"""
Personal Assistant Web UI - Tactical Bridge Interface

Architecture: User Input → Flask WebApp → LangChain Agent (agent.py) → Flask WebApp → Reply to User
Port: 5001 (configurable via WAHA_BRIDGE_PORT or WEB_UI_PORT)
Theme: Dark Military Tactical
"""

import os
import sys
import json
import uuid
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, render_template, session
from dotenv import load_dotenv

# Load environment variables
env_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\CloudPII\EnvVars\.env")
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    load_dotenv()  # fallback to local .env

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import Langchain.agent as Agent
import UI.cli as CLI
from Log.custom_logger import logger

app = Flask(__name__)
app.secret_key = os.getenv("WEB_UI_SECRET_KEY", "rpi-tactical-web-ui-2024")

# Configuration
WEB_UI_PORT = int(os.getenv("WEB_UI_PORT", 5001)) # Production port
# WEB_UI_PORT = int(os.getenv("WEB_UI_PORT", 5010)) # Testing port
DEFAULT_THREAD_ID = 9999  # Web UI gets its own thread namespace

# In-memory session store (replace with Redis for production scaling)
WEB_SESSIONS = {}

def get_or_create_web_session(session_id: str = None) -> dict:
    """Get or create a web session with thread isolation."""
    if session_id and session_id in WEB_SESSIONS:
        return WEB_SESSIONS[session_id]
    
    new_session_id = session_id or str(uuid.uuid4())[:8]
    thread_id = DEFAULT_THREAD_ID + len(WEB_SESSIONS) + 1
    
    WEB_SESSIONS[new_session_id] = {
        "session_id": new_session_id,
        "thread_id": thread_id,
        "created_at": datetime.now().isoformat(),
        "message_count": 0,
        "mode_llm": os.getenv("DEFAULT_WEB_LLM", "globalGemini02"),
        "mode_stream": "true",
        "mode_context": "yes",
        "history": []
    }
    return WEB_SESSIONS[new_session_id]

@app.route("/")
def index():
    """Serve the main chat interface (formerly minimal)."""
    web_session = get_or_create_web_session(session.get("web_session_id"))
    session["web_session_id"] = web_session["session_id"]
    return render_template("index.html", session=web_session)

@app.route("/old")
def old_interface():
    """Serve the old chat interface (formerly index)."""
    web_session = get_or_create_web_session(session.get("web_session_id"))
    session["web_session_id"] = web_session["session_id"]
    return render_template("old.html", session=web_session)

@app.route("/api/chat", methods=["POST"])
def chat():
    """Process user message through the agent pipeline."""
    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"error": "Missing 'message' field"}), 400
    
    user_message = data["message"].strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400
    
    # Get or create session
    web_session = get_or_create_web_session(session.get("web_session_id"))
    session["web_session_id"] = web_session["session_id"]
    
    # Update session config from request (allows dynamic model switching)
    web_session["mode_llm"] = data.get("mode_llm", web_session["mode_llm"])
    web_session["mode_stream"] = data.get("mode_stream", web_session["mode_stream"])
    web_session["mode_context"] = data.get("mode_context", web_session["mode_context"])
    
    try:
        # Process through CLI pipeline (same as WAHA bridge)
        logger.info(f"[WebUI] Processing message for session {web_session['session_id']}: {user_message[:50]}")
        
        # DEBUG: Check log paths
        from Log import custom_logger
        logger.info(f"[WebUI] Text log path: {custom_logger.log_path}")
        logger.info(f"[WebUI] JSON log path: {getattr(custom_logger, 'json_log_path', 'NOT SET')}")
        print(f"[WebUI DEBUG] Text log path: {custom_logger.log_path}", flush=True)
        print(f"[WebUI DEBUG] JSON log path: {getattr(custom_logger, 'json_log_path', 'NOT SET')}", flush=True)
        
        # Use the same ProcessCLIInput that WAHA bridge uses
        print(f"[WebUI DEBUG] Calling CLI.ProcessCLIInput...", flush=True)
        response = CLI.ProcessCLIInput(user_message, source="web_ui")
        print(f"[WebUI DEBUG] CLI.ProcessCLIInput returned: {repr(response)[:100]}", flush=True)
        
        if response is None:
            response = "(No output or command handled)"
        
        # Store in history
        web_session["history"].append({
            "role": "user",
            "content": user_message,
            "timestamp": datetime.now().isoformat()
        })
        web_session["history"].append({
            "role": "assistant",
            "content": str(response),
            "timestamp": datetime.now().isoformat()
        })
        web_session["message_count"] += 1
        
        # Keep history manageable (last 50 exchanges)
        if len(web_session["history"]) > 100:
            web_session["history"] = web_session["history"][-100:]
        
        return jsonify({
            "response": str(response),
            "session_id": web_session["session_id"],
            "thread_id": web_session["thread_id"],
            "message_count": web_session["message_count"]
        })
        
    except Exception as e:
        logger.exception(f"[WebUI] Error processing message: {e}")
        import traceback
        tb = traceback.format_exc()
        print(f"[WebUI] FULL TRACEBACK:\n{tb}", flush=True)
        return jsonify({
            "error": f"Processing error: {str(e)}",
            "traceback": tb,
            "session_id": web_session["session_id"]
        }), 500

@app.route("/api/session", methods=["GET"])
def get_session():
    """Get current session info."""
    web_session = get_or_create_web_session(session.get("web_session_id"))
    session["web_session_id"] = web_session["session_id"]
    return jsonify({
        "session_id": web_session["session_id"],
        "thread_id": web_session["thread_id"],
        "mode_llm": web_session["mode_llm"],
        "mode_stream": web_session["mode_stream"],
        "mode_context": web_session["mode_context"],
        "message_count": web_session["message_count"],
        "created_at": web_session["created_at"]
    })

@app.route("/api/session", methods=["POST"])
def update_session():
    """Update session configuration (model, streaming, context)."""
    data = request.get_json()
    web_session = get_or_create_web_session(session.get("web_session_id"))
    session["web_session_id"] = web_session["session_id"]
    
    if "mode_llm" in data:
        web_session["mode_llm"] = data["mode_llm"]
    if "mode_stream" in data:
        web_session["mode_stream"] = data["mode_stream"]
    if "mode_context" in data:
        web_session["mode_context"] = data["mode_context"]
    if "reset" in data and data["reset"]:
        # Reset thread for new conversation
        web_session["thread_id"] = DEFAULT_THREAD_ID + len(WEB_SESSIONS) + 1
        web_session["history"] = []
        web_session["message_count"] = 0
    
    return jsonify({"status": "updated", "session": {
        "session_id": web_session["session_id"],
        "thread_id": web_session["thread_id"],
        "mode_llm": web_session["mode_llm"],
        "mode_stream": web_session["mode_stream"],
        "mode_context": web_session["mode_context"]
    }})

@app.route("/api/history", methods=["GET"])
def get_history():
    """Get conversation history."""
    web_session = get_or_create_web_session(session.get("web_session_id"))
    return jsonify({"history": web_session["history"]})

@app.route("/api/models", methods=["GET"])
def get_models():
    """Get available LLM modes."""
    return jsonify({
        "models": [
            {"id": "local-4b", "name": "Local Qwen 3.5 4B (Ollama)", "category": "local"},
            {"id": "local-4b-no-tools", "name": "Local Qwen 3.5 4B (No Tools)", "category": "local"},
            {"id": "local-1b", "name": "Local Llama 3.2 1B (Ollama)", "category": "local"},
            {"id": "local-3b", "name": "Local Llama 3.2 3B (Ollama)", "category": "local"},
            {"id": "globalGemini01", "name": "Gemini 3.5 Flash Lite (Planning)", "category": "cloud"},
            {"id": "globalGemini02", "name": "Gemini 3.5 Flash (Fast Q&A)", "category": "cloud"},
            {"id": "globalGemini03", "name": "Gemini 3.5 Flash Lite (Alt)", "category": "cloud"},
            {"id": "globalChatgpt01", "name": "GPT-5.5 (Planning)", "category": "cloud"},
            {"id": "globalChatgpt02", "name": "GPT-5.4 (Execution)", "category": "cloud"},
            {"id": "globalMistral01", "name": "Mistral Leanstral 2603", "category": "cloud"},
            {"id": "globalMistral02", "name": "Mistral Ministral 8B", "category": "cloud"},
            {"id": "globalGroq01", "name": "Groq GPT-OSS 120B", "category": "cloud"},
            {"id": "globalGroq02", "name": "Groq Qwen 3.8 27B", "category": "cloud"},
            {"id": "globalOpenRouter01", "name": "OpenRouter Nemotron 3 Ultra", "category": "cloud"},
            {"id": "globalOpenRouter02", "name": "OpenRouter Nemotron 3.5 Lightning", "category": "cloud"},
            {"id": "globalNvidia01", "name": "NVIDIA Nemotron 3 Ultra", "category": "cloud"},
            {"id": "globalNvidia02", "name": "NVIDIA Mistral Large 2", "category": "cloud"},
        ],
        "current": get_or_create_web_session(session.get("web_session_id"))["mode_llm"]
    })

@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "rpi-web-ui",
        "version": "1.0.0",
        "active_sessions": len(WEB_SESSIONS)
    })

if __name__ == "__main__":
    print("=" * 60)
    print("  RPI TACTICAL WEB UI - PERSONAL ASSISTANT BRIDGE")
    print(f"  Port: {WEB_UI_PORT}")
    print("  Architecture: Flask -> LangChain Agent -> Response")
    print("  Theme: Dark Military Tactical")
    print("=" * 60)
    print(f"\n[WebUI] Starting on http://0.0.0.0:{WEB_UI_PORT}")
    print(f"[WebUI] Default LLM: {os.getenv('DEFAULT_WEB_LLM', 'globalGemini02')}")
    print(f"[WebUI] Thread namespace: {DEFAULT_THREAD_ID}+")
    app.run(host="0.0.0.0", port=WEB_UI_PORT, debug=False, threaded=True)