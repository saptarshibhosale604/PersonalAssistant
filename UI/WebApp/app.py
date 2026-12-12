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
import base64
import tempfile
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

# Add project root to path FIRST
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Import session resume parser
import Langchain.sessionResume as sessionResume
import Langchain.agent as Agent
import UI.cli as CLI
from Log.custom_logger import logger

app = Flask(__name__)
app.secret_key = os.getenv("WEB_UI_SECRET_KEY", "rpi-tactical-web-ui-2024")

# Configuration
WEB_UI_PORT = int(os.getenv("WEB_UI_PORT", 5001)) # Production port
# WEB_UI_PORT = int(os.getenv("WEB_UI_PORT", 5010)) # Testing port
DEFAULT_THREAD_ID = 9999  # Web UI gets its own thread namespace

# Session Resume Configuration
SESSION_LOG_DIR = "./Log/SessionLog"
MAX_RESUME_LOGS_LISTED = 20
MAX_RESUME_TURNS = 20  # Should match Langchain/sessionResume.MAX_RESUME_TURNS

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


def find_matching_log(partial: str) -> str:
    """
    Find a session log file matching the given partial name.
    Mirrors CLI fuzzy matching logic: prefers session_<partial>_ prefix, falls back to substring.
    """
    log_dir = SESSION_LOG_DIR
    if not os.path.exists(log_dir):
        raise FileNotFoundError(f"Session log directory not found: {log_dir}")
    
    log_files = sorted(
        [f for f in os.listdir(log_dir) if f.endswith((".log", ".json"))],
        key=lambda x: os.path.getmtime(os.path.join(log_dir, x)),
        reverse=True
    )
    
    if not log_files:
        raise FileNotFoundError("No session logs found")
    
    # Exact prefix match: session_<partial>_
    matched = next((f for f in log_files if f.lower().startswith(f"session_{partial}_")), None)
    if not matched:
        # Substring match
        matched = next((f for f in log_files if partial.lower() in f.lower()), None)
    
    if not matched:
        raise FileNotFoundError(f"No session log matching '{partial}'")
    
    return os.path.join(log_dir, matched)


def load_session_log_to_web_session(log_filename: str, web_session: dict) -> dict:
    """
    Load a session log into the web session.
    Parses the log, seeds agent memory, and updates the web session with new thread_id and history.
    Returns: {"turns_loaded": int, "history": list, "thread_id": int, "mode_llm": str}
    """
    # Resolve log file path (handle both full filename and partial)
    if os.path.exists(log_filename):
        log_path = log_filename
    else:
        log_path = find_matching_log(log_filename)
    
    # Parse turns from the log
    turns = sessionResume.ParseSessionLog(log_path, maxTurns=MAX_RESUME_TURNS)
    
    if not turns:
        return {
            "turns_loaded": 0,
            "history": [],
            "thread_id": web_session["thread_id"],
            "mode_llm": web_session["mode_llm"]
        }
    
    # Generate new thread_id (avoid collision with existing sessions)
    max_thread_id = max([s["thread_id"] for s in WEB_SESSIONS.values()], default=DEFAULT_THREAD_ID)
    new_thread_id = max_thread_id + 1
    
    # Seed agent memory (LangGraph checkpointer)
    mode_llm = web_session["mode_llm"]
    turns_seeded = Agent.SeedThreadHistory(new_thread_id, mode_llm, turns)
    
    # Convert turns to Web UI history format
    history = []
    for user_input, agent_output in turns:
        history.append({
            "role": "user",
            "content": user_input,
            "timestamp": datetime.now().isoformat()
        })
        history.append({
            "role": "assistant",
            "content": agent_output,
            "timestamp": datetime.now().isoformat()
        })
    
    # Update web session
    web_session["thread_id"] = new_thread_id
    web_session["history"] = history
    web_session["message_count"] = len(history) // 2
    
    return {
        "turns_loaded": turns_seeded,
        "history": history,
        "thread_id": new_thread_id,
        "mode_llm": mode_llm
    }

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

PIPER_DEFAULT_VOICE = "en_US-lessac-medium"


def _get_piper_voices():
    """Piper voice list, sourced from TextToSpeech/textToSpeechPiper.py."""
    try:
        from TextToSpeech.textToSpeechPiper import list_available_voices
        voices = list_available_voices()
        if voices:
            return voices
    except Exception as e:
        logger.warning(f"[WebUI] Could not load Piper voice list: {e}")
    return [PIPER_DEFAULT_VOICE]


def get_tts_config():
    """Get TTS configuration from mode config (Piper only for the Web UI)."""
    try:
        import UI.cli as CLI
        modes = CLI.LoadModes() or {}
        piper_voices = _get_piper_voices()

        voice = modes.get("mode-tts-voice") or PIPER_DEFAULT_VOICE
        if voice not in piper_voices:
            voice = PIPER_DEFAULT_VOICE

        return {
            "enabled": modes.get("mode-output") == "speech",
            "engine": "piper",
            "voice": voice,
            "auto_play": str(modes.get("mode-tts-auto-play", "false")).lower() == "true",
            "available_voices": piper_voices
        }
    except Exception as e:
        logger.warning(f"[WebUI] Could not load TTS config: {e}")
        return {
            "enabled": False,
            "engine": "piper",
            "voice": PIPER_DEFAULT_VOICE,
            "auto_play": False,
            "available_voices": [PIPER_DEFAULT_VOICE]
        }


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
        
        # Get TTS config for this response
        tts_config = get_tts_config()
        
        return jsonify({
            "response": str(response),
            "session_id": web_session["session_id"],
            "thread_id": web_session["thread_id"],
            "message_count": web_session["message_count"],
            "tts_enabled": tts_config["enabled"],
            "tts_engine": tts_config["engine"],
            "tts_voice": tts_config["voice"],
            "tts_auto_play": tts_config["auto_play"],
            "tts_text": str(response)  # Text to be spoken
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
    
    # Include TTS configuration
    tts_config = get_tts_config()
    
    return jsonify({
        "session_id": web_session["session_id"],
        "thread_id": web_session["thread_id"],
        "mode_llm": web_session["mode_llm"],
        "mode_stream": web_session["mode_stream"],
        "mode_context": web_session["mode_context"],
        "message_count": web_session["message_count"],
        "created_at": web_session["created_at"],
        "tts_config": tts_config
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


@app.route("/api/session-logs", methods=["GET"])
def list_session_logs():
    """List available session logs for resume dropdown."""
    log_dir = SESSION_LOG_DIR
    if not os.path.exists(log_dir):
        return jsonify({"logs": []})
    
    log_files = sorted(
        [f for f in os.listdir(log_dir) if f.endswith(".json")],
        key=lambda x: os.path.getmtime(os.path.join(log_dir, x)),
        reverse=True
    )
    
    logs = []
    for f in log_files[:MAX_RESUME_LOGS_LISTED]:
        path = os.path.join(log_dir, f)
        stat = os.stat(path)
        # Quick parse for metadata
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fp:
                data = json.load(fp)
            turns_count = len(data.get("turns", []))
            created = data.get("session_meta", {}).get("created_at", "")
        except Exception:
            turns_count = 0
            created = ""
        
        logs.append({
            "filename": f,
            "size": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            "created": created,
            "turns": turns_count
        })
    
    return jsonify({"logs": logs})


@app.route("/api/resume", methods=["POST"])
def resume_session():
    """
    Resume a previous session by loading its history into the current web session.
    Request:  { "session_log": "session_1234_2026-12-09_10-10-38.json" }
    Response: { "status": "success", "turns_loaded": 15, "history": [...], "thread_id": 10001, "mode_llm": "..." }
    """
    data = request.get_json()
    if not data or "session_log" not in data:
        return jsonify({"error": "Missing 'session_log' field"}), 400
    
    session_log = data["session_log"].strip()
    if not session_log:
        return jsonify({"error": "Empty session_log"}), 400
    
    # Get or create web session
    web_session = get_or_create_web_session(session.get("web_session_id"))
    session["web_session_id"] = web_session["session_id"]
    
    try:
        result = load_session_log_to_web_session(session_log, web_session)
        
        return jsonify({
            "status": "success",
            "turns_loaded": result["turns_loaded"],
            "history": result["history"],
            "thread_id": result["thread_id"],
            "mode_llm": result["mode_llm"]
        })
        
    except FileNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        logger.exception(f"[WebUI] Error resuming session: {e}")
        import traceback
        tb = traceback.format_exc()
        return jsonify({
            "error": f"Resume failed: {str(e)}",
            "traceback": tb
        }), 500


@app.route("/api/tts", methods=["POST"])
def tts_synthesize():
    """Generate TTS audio for web UI playback using backend engines (Piper/gTTS)."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Missing request body"}), 400
    
    text = data.get("text", "").strip()
    voice = (data.get("voice") or PIPER_DEFAULT_VOICE).strip()
    engine = (data.get("engine") or "piper").strip().lower()

    # Only allow known Piper voices (prevents arbitrary model downloads)
    if engine == "piper" and voice not in _get_piper_voices():
        voice = PIPER_DEFAULT_VOICE
    
    if not text:
        return jsonify({"error": "No text provided"}), 400
    
    # Limit text length for TTS (prevent abuse)
    if len(text) > 5000:
        text = text[:5000] + "... [truncated]"
    
    try:
        if engine == "piper":
            # Use Piper TTS (local, high quality)
            from TextToSpeech.textToSpeechPiper import synthesize_to_file
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                temp_path = tmp.name
            
            success = synthesize_to_file(text, temp_path, voice_name=voice)
            if success:
                with open(temp_path, "rb") as f:
                    audio_data = base64.b64encode(f.read()).decode('utf-8')
                os.unlink(temp_path)
                return jsonify({
                    "audio_base64": audio_data,
                    "format": "wav",
                    "voice": voice,
                    "engine": "piper"
                })
            else:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                return jsonify({"error": "Piper synthesis failed"}), 500
                
        elif engine == "gtts":
            # Use gTTS (online, Google voices)
            from gtts import gTTS
            
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                temp_path = tmp.name
            
            tts = gTTS(text=text, lang='en', slow=False)
            tts.save(temp_path)
            
            with open(temp_path, "rb") as f:
                audio_data = base64.b64encode(f.read()).decode('utf-8')
            os.unlink(temp_path)
            
            return jsonify({
                "audio_base64": audio_data,
                "format": "mp3",
                "voice": "gtts-default",
                "engine": "gtts"
            })
            
        else:
            return jsonify({"error": f"Unknown TTS engine: {engine}"}), 400
            
    except Exception as e:
        logger.exception(f"[WebUI] TTS synthesis error: {e}")
        return jsonify({"error": str(e)}), 500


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