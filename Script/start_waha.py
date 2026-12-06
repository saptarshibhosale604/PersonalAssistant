"""
README / Overview:
--------------------------------------------------
PersonalAssistant Startup Script (start_waha.py)

Automates the startup sequence according to SSB's streamlined plan:
1. STEP 1: Check if Docker is launched; if not, launch it.
2. STEP 2: Check if the 'waha' container is running; if not, start it.
3. STEP 3: Check session status (STARTING -> wait 3s, SCAN_QR_CODE -> display QR, etc.).
4. STEP 4: Configure webhook and wait until status becomes 'WORKING'.
5. STEP 5: Summarize progress, wait 3 seconds for user digest, and launch waha_bridge.

Usage:
    python Script/start_waha.py
--------------------------------------------------
"""

import os
import time
import subprocess
import requests
from pathlib import Path
from dotenv import load_dotenv

def main():
    # Load environment variables
    env_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\CloudPII\EnvVars\.env")
    if not env_path.exists():
        raise FileNotFoundError(f"Configuration file not found at {env_path}")
        
    print(f"Loading environment variables from {env_path}...")
    load_dotenv(dotenv_path=env_path)
    
    api_key = os.getenv("WAHA_API_KEY")
    base_url = os.getenv("WAHA_API_URL")
    session_name = os.getenv("WAHA_SESSION", "default")
    bridge_port = os.getenv("WAHA_BRIDGE_PORT")
    webhook_url = f"http://host.docker.internal:{bridge_port}/webhook"

    # ==========================================
    # PROMPT: Background PowerShell F11 Jiggler
    # ==========================================
    print("\n----------------------------------------")
    prompt_input = input("[TACTICAL PROMPT] Would you like to start the background PowerShell keep-alive script (presses F11 every 4 mins)? [Y/n]: ").strip().lower()
    
    start_jiggler = True
    if prompt_input in ["n", "no"]:
        start_jiggler = False
        print("[INFO] Background PowerShell keep-alive script disabled by user.")
    else:
        print("[INFO] Background PowerShell keep-alive script enabled (Default: Y).")

    jiggler_process = None
    if start_jiggler:
        print("Initializing Anti-Sleep Keep-Alive Jiggler in background...")
        jiggler_cmd = "powershell -Command \"while ($true) { $wscript = New-Object -ComObject Wscript.Shell; $wscript.SendKeys('{F11}'); Start-Sleep -Seconds 240 }\""
        jiggler_process = subprocess.Popen(jiggler_cmd, shell=True)
        print("[SUCCESS] Anti-Sleep Keep-Alive Jiggler active in background.")

    # ==========================================
    # STEP 1: Check & Launch Docker
    # ==========================================
    print("\n----------------------------------------")
    print("STEP 01: Checking Docker status...")
    docker_running = False
    try:
        res = subprocess.run(["docker", "info"], capture_output=True, text=True)
        if res.returncode == 0:
            docker_running = True
    except Exception:
        pass

    if docker_running:
        print("[INFO] Docker is already running!")
    else:
        print("[INFO] Docker is not running. Launching Docker Desktop...")
        subprocess.Popen(["C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe"])
        
        print("Waiting for Docker daemon to start...")
        max_attempts = 60
        attempt = 0
        while attempt < max_attempts:
            attempt += 1
            try:
                res = subprocess.run(["docker", "info"], capture_output=True, text=True)
                if res.returncode == 0:
                    docker_running = True
                    break
            except Exception:
                pass
            print(f"Waiting for Docker engine... (Attempt {attempt}/{max_attempts})")
            time.sleep(3)
            
        if not docker_running:
            raise Exception("Docker Desktop failed to start within the expected time.")
        print("[SUCCESS] Docker Desktop is up and running!")

    # ==========================================
    # STEP 2: Check & Launch WAHA Container
    # ==========================================
    print("\n----------------------------------------")
    print("STEP 02: Checking WAHA container status...")
    container_running = False
    try:
        res = subprocess.run(["docker", "inspect", "-f", "{{.State.Running}}", "waha"], capture_output=True, text=True)
        if res.returncode == 0 and res.stdout.strip() == "true":
            container_running = True
    except Exception:
        pass

    if container_running:
        print("[INFO] WAHA container 'waha' is already running!")
    else:
        print("[INFO] WAHA container is not running. Starting container...")
        whatsapp_dir = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\UI\WhatsApp")
        os.chdir(whatsapp_dir)
        
        # Remove stopped container if exists
        subprocess.run(["docker", "rm", "-f", "waha"], capture_output=True)
        
        cmd = f'docker run -d -it --env-file "{whatsapp_dir}/.env" -v "{whatsapp_dir}/sessions:/app/.sessions" --rm -p 3000:3000 --name waha devlikeapro/waha'
        print(f"Command: {cmd}")
        subprocess.run(cmd, shell=True, check=True)
        print("Waiting 15 seconds for WAHA container initialization...")
        time.sleep(15)

    # ==========================================
    # STEP 3: Check Session Status & Handle QR Code / STARTING
    # ==========================================
    print("\n----------------------------------------")
    print("STEP 03: Checking WAHA session status...")
    
    status_ready = False
    max_attempts = 30
    attempt = 0
    failed_count = 0
    max_failed_before_qr = 5
    
    while attempt < max_attempts and not status_ready:
        attempt += 1
        try:
            res = requests.get(
                f"{base_url}/api/sessions/{session_name}",
                headers={"x-api-key": api_key},
                timeout=5
            )
            if res.status_code == 200:
                data = res.json()
                status = data.get("status")
                print(f"[Session Status] Attempt {attempt}: {status}")
                
                if status == "WORKING":
                    print("[INFO] Session is already WORKING!")
                    status_ready = True
                    break
                elif status == "STARTING":
                    print("[INFO] Session is starting up. Waiting 3 seconds...")
                    time.sleep(3)
                    continue
                elif status in ("SCAN_QR_CODE", "PAIRING"):
                    print(f"\n[!] WAHA requires WhatsApp authentication (QR Code required)!")
                    print(f"[INFO] Fetching QR Code image / data from WAHA API...")
                    try:
                        # Try correct endpoint paths
                        for qr_url in [
                            f"{base_url}/api/sessions/{session_name}/auth/qr?format=image",
                            f"{base_url}/api/auth/qr?session={session_name}&format=image",
                            f"{base_url}/api/screenshot?session={session_name}"
                        ]:
                            qr_res = requests.get(qr_url, headers={"x-api-key": api_key}, timeout=5)
                            if qr_res.status_code == 200:
                                qr_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\UI\WhatsApp\qr_code.png")
                                qr_path.write_bytes(qr_res.content)
                                print(f"[SUCCESS] QR Code saved to: {qr_path.absolute()}")
                                try:
                                    os.startfile(str(qr_path.absolute()))
                                except Exception:
                                    pass
                                break
                    except Exception as qr_err:
                        print(f"[WARN] Could not automatically download QR image: {qr_err}")
                    
                    print(f"Please scan the QR code (opened automatically or via dashboard at {base_url}/dashboard/)")
                    input("Press Enter once you have scanned the QR code and WhatsApp is connected...")
                elif status == "FAILED":
                    failed_count += 1
                    print(f"[WARN] Session status is FAILED (count: {failed_count}/{max_failed_before_qr})")
                    
                    if failed_count >= max_failed_before_qr:
                        print(f"\n[TACTICAL ACTION] Session FAILED {max_failed_before_qr} times. Attempting to fetch QR code for re-authentication...")
                        try:
                            # Try to get QR code for re-authentication
                            for qr_url in [
                                f"{base_url}/api/sessions/{session_name}/auth/qr?format=image",
                                f"{base_url}/api/auth/qr?session={session_name}&format=image",
                                f"{base_url}/api/screenshot?session={session_name}"
                            ]:
                                qr_res = requests.get(qr_url, headers={"x-api-key": api_key}, timeout=5)
                                if qr_res.status_code == 200:
                                    qr_path = Path(r"E:\WORK\PROJECT\git\PersonalAssistant\UI\WhatsApp\qr_code.png")
                                    qr_path.write_bytes(qr_res.content)
                                    print(f"[SUCCESS] QR Code saved to: {qr_path.absolute()}")
                                    try:
                                        os.startfile(str(qr_path.absolute()))
                                    except Exception:
                                        pass
                                    break
                            print(f"[!] WAHA requires WhatsApp re-authentication (QR Code required)!")
                            print(f"Please scan the QR code (opened automatically or via dashboard at {base_url}/dashboard/)")
                            input("Press Enter once you have scanned the QR code and WhatsApp is connected...")
                            failed_count = 0  # Reset counter after QR attempt
                        except Exception as qr_err:
                            print(f"[WARN] Could not fetch QR code: {qr_err}")
                            print("[INFO] Waiting 3 seconds before retry...")
                            time.sleep(3)
                    else:
                        print("[INFO] Waiting 3 seconds before retry...")
                        time.sleep(3)
                else:
                    print(f"[INFO] Status is '{status}'. Waiting 3 seconds...")
                    time.sleep(3)
            elif res.status_code == 404:
                print(f"[INFO] Session '{session_name}' does not exist yet (404). Creating/Starting session via POST...")
                create_res = requests.post(
                    f"{base_url}/api/sessions",
                    headers={"x-api-key": api_key, "Content-Type": "application/json"},
                    json={"name": session_name, "start": True}
                )
                if create_res.status_code in (200, 201):
                    print(f"[SUCCESS] Session '{session_name}' created and started successfully!")
                    time.sleep(5)
                else:
                    print(f"[WARN] Failed to create session (Status {create_res.status_code}: {create_res.text}). Retrying in 3s...")
                    time.sleep(3)
            else:
                print(f"[INFO] Waiting for session API... Status code {res.status_code}")
                time.sleep(3)
        except Exception as e:
            print(f"[INFO] Connecting to WAHA API... ({e})")
            time.sleep(3)

    # ==========================================
    # STEP 4: Configure Webhook & Wait for WORKING
    # ==========================================
    print("\n----------------------------------------")
    print("STEP 04: Configuring webhook & verifying WORKING status...")
    
    payload = {
        "config": {
            "webhooks": [{"url": webhook_url, "events": ["message.any"]}],
            "ignore": {"status": True, "groups": True, "channels": True, "broadcast": True}
        }
    }
    
    res = requests.put(
        f"{base_url}/api/sessions/{session_name}",
        headers={"x-api-key": api_key, "Content-Type": "application/json"},
        json=payload
    )
    res.raise_for_status()
    print("[SUCCESS] Webhook configured successfully:", res.json())

    print("Waiting for session status to become 'WORKING'...")
    working_confirmed = False
    attempt = 0
    while attempt < 30:
        attempt += 1
        try:
            res = requests.get(
                f"{base_url}/api/sessions/{session_name}",
                headers={"x-api-key": api_key}
            )
            if res.status_code == 200:
                data = res.json()
                status = data.get("status")
                if status == "WORKING":
                    print("[SUCCESS] WAHA session status is WORKING!")
                    working_confirmed = True
                    break
                else:
                    print(f"Current status: {status}. Waiting... (Attempt {attempt}/30)")
            else:
                print(f"Polling session status... Code {res.status_code}")
        except Exception as e:
            print(f"Polling session status... ({e})")
        time.sleep(3)

    if not working_confirmed:
        raise Exception("WAHA session did not reach 'WORKING' status.")

    # ==========================================
    # STEP 5: Summarize & Launch Bridge + Anti-Sleep Keep-Alive Status
    # ==========================================
    print("\n----------------------------------------")
    print("STEP 05: Summary & Bridge Launch")
    print("----------------------------------------")
    print("SUMMARY OF ACTIONS:")
    print("1. Docker Desktop: Running & Verified")
    print("2. WAHA Container ('waha'): Active & Listening")
    print("3. WAHA Session Status: WORKING")
    print(f"4. Webhook Configured: {webhook_url}")
    if jiggler_process:
        print("5. Anti-Sleep PowerShell Keep-Alive: Active (Sending {F11} every 4 minutes)")
    else:
        print("5. Anti-Sleep PowerShell Keep-Alive: Disabled by user")
    print("----------------------------------------")

    print("Pausing for 3 seconds for you to digest this information...")
    time.sleep(3)
    
    print("\nLaunching Python WAHA Bridge (`waha_bridge.py`)...")
    root_dir = Path(r"E:\WORK\PROJECT\git\PersonalAssistant")
    os.chdir(root_dir)
    
    try:
        cmd = "python -m UI.WhatsApp.waha_bridge"
        print(f"Running command: {cmd}")
        subprocess.run(cmd, shell=True, check=True)
    finally:
        # Ensure jiggler process is terminated when bridge exits
        if jiggler_process:
            print("\n[INFO] Terminating Anti-Sleep Keep-Alive Jiggler...")
            try:
                subprocess.run(f"taskkill /f /pid {jiggler_process.pid} /t", capture_output=True)
            except Exception:
                jiggler_process.terminate()

if __name__ == "__main__":
    main()
