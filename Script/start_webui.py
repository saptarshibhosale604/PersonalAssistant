"""
README / Overview:
--------------------------------------------------
PersonalAssistant Web UI Startup Script (start_webui.py)

Launches the Flask Web UI bridge on port 5001.
Architecture mirrors WAHA bridge: Flask -> CLI.ProcessCLIInput() -> Agent.Main()

Usage:
    python Script/start_webui.py
--------------------------------------------------
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    print("=" * 60)
    print("  RPI TACTICAL WEB UI - STARTUP SEQUENCE INITIATED")
    print("=" * 60)
    
    # Project root
    root_dir = Path(r"E:\WORK\PROJECT\git\PersonalAssistant")
    os.chdir(root_dir)
    
    # Verify critical files
    webapp_path = root_dir / "UI" / "WebApp" / "app.py"
    if not webapp_path.exists():
        print(f"[ERROR] Web UI app not found at {webapp_path}")
        sys.exit(1)
    
    print(f"[INFO] Project root: {root_dir}")
    print(f"[INFO] Web UI entry: {webapp_path}")
    
    # Verify environment
    print("\n[STEP] Verifying environment configuration...")
    env_path = root_dir / "CloudPII" / "EnvVars" / ".env"
    if env_path.exists():
        print(f"[SUCCESS] Environment config found: {env_path}")
    else:
        print(f"[WARN] Environment config not found at {env_path}")
        print("       Cloud API models (Gemini, Groq, etc.) may not work")
    
    # Launch Web UI
    print("\n[STEP] Launching RPI Tactical Web UI...")
    print("=" * 60)
    print("  Web UI will be available at: http://localhost:5001")
    print("  Architecture: Flask -> CLI.ProcessCLIInput() -> Agent.Main()")
    print("  Theme: Dark Military Tactical")
    print("  Models: 17 available (Local Ollama + Cloud APIs)")
    print("=" * 60)
    print("\nPress Ctrl+C to stop the server\n")
    
    try:
        # Run as module to ensure proper imports
        cmd = [sys.executable, "-m", "UI.WebApp.app"]
        subprocess.run(cmd, check=True)
    except KeyboardInterrupt:
        print("\n\n[SHUTDOWN] Web UI terminated by user")
    except subprocess.CalledProcessError as e:
        print(f"\n[ERROR] Web UI exited with code {e.returncode}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Failed to launch Web UI: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()