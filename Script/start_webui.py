"""
README / Overview:
--------------------------------------------------
PersonalAssistant Web UI Startup Script (start_webui.py)

Launches the Flask Web UI bridge on port 5001.
Architecture mirrors WAHA bridge: Flask → CLI.ProcessCLIInput() → Agent.Main()

Usage:
    python Script/start_webui.py
--------------------------------------------------
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def main():
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  RPI TACTICAL WEB UI - STARTUP SEQUENCE INITIATED           ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    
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
    
    # Check Docker (needed for Ollama local models)
    print("\n[STEP 01] Checking Docker status...")
    docker_running = False
    try:
        res = subprocess.run(["docker", "info"], capture_output=True, text=True)
        if res.returncode == 0:
            docker_running = True
            print("[SUCCESS] Docker is running")
        else:
            print("[WARN] Docker not running - local Ollama models unavailable")
    except Exception:
        print("[WARN] Docker not accessible - local Ollama models unavailable")
    
    # Check Ollama if Docker running
    if docker_running:
        print("\n[STEP 02] Checking Ollama container...")
        try:
            res = subprocess.run(["docker", "ps", "--filter", "name=ollamaLocal", "--format", "{{.Names}}"], capture_output=True, text=True)
            if "ollamaLocal" in res.stdout:
                print("[SUCCESS] Ollama container 'ollamaLocal' is running")
            else:
                print("[INFO] Ollama container not found. Starting...")
                subprocess.run([
                    "docker", "run", "-d", "--rm",
                    "-v", "ollama:/root/.ollama",
                    "-v", f"{root_dir}:/root/ProjectRpi",
                    "-p", "11434:11434",
                    "--name", "ollamaLocal",
                    "personal_assistant"
                ], check=False)
                print("Waiting for Ollama to initialize...")
                time.sleep(10)
        except Exception as e:
            print(f"[WARN] Ollama check failed: {e}")
    
    # Verify environment
    print("\n[STEP 03] Verifying environment configuration...")
    env_path = root_dir / "CloudPII" / "EnvVars" / ".env"
    if env_path.exists():
        print(f"[SUCCESS] Environment config found: {env_path}")
    else:
        print(f"[WARN] Environment config not found at {env_path}")
        print("       Cloud API models (Gemini, Groq, etc.) may not work")
    
    # Launch Web UI
    print("\n[STEP 04] Launching RPI Tactical Web UI...")
    print("══════════════════════════════════════════════════════════════")
    print("  Web UI will be available at: http://localhost:5001")
    print("  Architecture: Flask → CLI.ProcessCLIInput() → Agent.Main()")
    print("  Theme: Dark Military Tactical")
    print("  Models: 17 available (Local Ollama + Cloud APIs)")
    print("══════════════════════════════════════════════════════════════")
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