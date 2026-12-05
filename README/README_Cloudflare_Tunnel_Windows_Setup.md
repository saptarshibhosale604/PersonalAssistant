# Cloudflare Tunnel Setup for Windows Native Deployment

> **Mission:** Expose Flask Web UI (port 5001) on Windows host via Cloudflare Zero Trust Tunnel
> **Status:** IN PROGRESS — cloudflared installed, awaiting domain configuration

---

## 📋 EXECUTIVE SUMMARY

| Parameter | Value |
|-----------|-------|
| **Host OS** | Windows 11 (bare metal, no Docker) |
| **Target App** | Flask Web UI → `python -m UI.WebApp.app` |
| **Local Port** | 5001 |
| **Tunnel Binary** | `C:\Users\LENOVO\bin\cloudflared.exe` |
| **Version** | 2026.11.2 (built 2026-11-23T03:41 UTC) |
| **Config Path** | `%USERPROFILE%\.cloudflared\config.yml` |
| **Credentials Path** | `%USERPROFILE%\.cloudflared\<TUNNEL_UUID>.json` |
| **Service Name** | `cloudflared` (Windows Service) |

---

## ✅ COMPLETED STEPS

### 1. Binary Installation
```powershell
# Downloaded from GitHub releases
curl -L -o "%TEMP%\cloudflared.exe" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"

# Installed to user bin directory (no admin required)
mkdir "%USERPROFILE%\bin" 2>nul
copy /Y "%TEMP%\cloudflared.exe" "%USERPROFILE%\bin\cloudflared.exe"

# Added to User PATH
setx PATH "%PATH%;%USERPROFILE%\bin"
```

### 2. Verification
```cmd
C:\Users\LENOVO\bin\cloudflared.exe --version
# Output: cloudflared version 2026.11.2 (built 2026-11-23T03:41 UTC)
```

---

## ⏳ PENDING STEPS — AWAITING DOMAIN DECISION

### OPTION A: CUSTOM DOMAIN (RECOMMENDED FOR PRODUCTION)
**Prerequisites:** Domain managed on Cloudflare (e.g., `yourdomain.com`)

```powershell
# 1. Authenticate (opens browser)
C:\Users\LENOVO\bin\cloudflared.exe tunnel login

# 2. Create tunnel
C:\Users\LENOVO\bin\cloudflared.exe tunnel create rpi-webui-windows

# 3. Route DNS (replace with your domain/subdomain)
C:\Users\LENOVO\bin\cloudflared.exe tunnel route dns rpi-webui-windows rpi.yourdomain.com

# 4. Create config.yml
@"
tunnel: <TUNNEL_UUID>
credentials-file: %USERPROFILE%\.cloudflared\<TUNNEL_UUID>.json

ingress:
  - hostname: rpi.yourdomain.com
    service: http://localhost:5001
    originRequest:
      httpHostHeader: localhost:5001
  - service: http_status:404
"@ | Out-File -Encoding utf8 "%USERPROFILE%\.cloudflared\config.yml"

# 5. Install as Windows Service (auto-start, survives reboot)
C:\Users\LENOVO\bin\cloudflared.exe service install
Start-Service cloudflared
Set-Service cloudflared -StartupType Automatic
```

**Result:** `https://rpi.yourdomain.com` — Global, HTTPS, DDoS protected, Zero Trust ready

---

### OPTION B: QUICK TUNNEL (EPHEMERAL, NO DOMAIN NEEDED)
**For immediate testing only — URL changes on restart**

```powershell
# No authentication required
C:\Users\LENOVO\bin\cloudflared.exe tunnel --url http://localhost:5001

# Output example:
# 2026/12/03 18:45:12 Starting tunnel for http://localhost:5001
# 2026/12/03 18:45:13 Tunnel URL: https://random-name.trycloudflare.com
```

**Result:** `https://<random>.trycloudflare.com` — Works instantly, no config, no persistence

---

## 🔧 SERVICE MANAGEMENT COMMANDS

| Action | Command |
|--------|---------|
| **Start** | `Start-Service cloudflared` |
| **Stop** | `Stop-Service cloudflared` |
| **Restart** | `Restart-Service cloudflared` |
| **Status** | `Get-Service cloudflared` |
| **Logs** | `Get-WinEvent -LogName Application -Source cloudflared -MaxEvents 50` |
| **Config Test** | `C:\Users\LENOVO\bin\cloudflared.exe tunnel run --config %USERPROFILE%\.cloudflared\config.yml` |
| **List Tunnels** | `C:\Users\LENOVO\bin\cloudflared.exe tunnel list` |
| **Delete Tunnel** | `C:\Users\LENOVO\bin\cloudflared.exe tunnel delete <TUNNEL_UUID>` |

---

## 🛡️ ZERO TRUST ACCESS POLICIES (POST-DEPLOY)

After tunnel is running, configure at: **https://dash.cloudflare.com → Zero Trust → Access → Applications**

### Recommended Policies for RPI Web UI:

| Policy | Action | Selector | Value |
|--------|--------|----------|-------|
| **Admin Access** | Allow | Emails | `your-email@domain.com` |
| **Operator Access** | Allow | Email Domain | `@yourcompany.com` |
| **MFA Required** | Require | Everyone | TOTP / WebAuthn |
| **Device Posture** | Require | WARP | Managed device, disk encryption, OS version |
| **Geo Block** | Block | Country | `CN, RU, KP, IR` (adjust as needed) |
| **Rate Limit** | Limit | Per IP | 100 req/min |

---

## 🔍 TROUBLESHOOTING

### Tunnel Won't Start
```powershell
# Check config syntax
C:\Users\LENOVO\bin\cloudflared.exe tunnel run --config %USERPROFILE%\.cloudflared\config.yml

# Check service logs
Get-WinEvent -LogName Application -Source cloudflared -MaxEvents 20 | Format-List TimeCreated, Message
```

### Flask App Not Accessible
```powershell
# Verify Flask is running on 5001
netstat -ano | findstr :5001
curl http://localhost:5001
```

### DNS Not Resolving
```powershell
# Verify DNS propagation
nslookup rpi.yourdomain.com
# Should return Cloudflare IPs (104.x.x.x, 172.x.x.x)
```

### Certificate Issues
- Cloudflare handles TLS automatically
- Origin (localhost:5001) uses HTTP — Cloudflare terminates HTTPS at edge
- No local certs needed

---

## 📁 FILE LOCATIONS SUMMARY

| File | Path |
|------|------|
| **Binary** | `C:\Users\LENOVO\bin\cloudflared.exe` |
| **Config** | `C:\Users\LENOVO\.cloudflared\config.yml` |
| **Credentials** | `C:\Users\LENOVO\.cloudflared\<TUNNEL_UUID>.json` |
| **Service** | `cloudflared` (Windows Service Manager) |
| **Logs** | Windows Event Viewer → Application → Source: cloudflared |

---

## 🐍 AUTOMATED QUICK TUNNEL SCRIPT (QR CODE GENERATOR)

**Location:** `Script\start_cloudflare.py`

### Overview
A Python automation script that:
- Launches Cloudflare Quick Tunnel (`cloudflared tunnel --url http://localhost:5001`)
- Captures the ephemeral `trycloudflare.com` URL in real-time
- Generates a QR code image (`quick_tunnel_qr.png`) for instant mobile access
- Displays ASCII QR code in terminal for immediate scanning

### Dependencies
```powershell
pip install qrcode[pil] pillow
```

### Usage
```powershell
# Default (Flask on 5001, cloudflared at C:\Users\LENOVO\bin\cloudflared.exe)
python Script\start_cloudflare.py

# Custom parameters
python Script\start_cloudflare.py <cloudflared_path> <local_url> <qr_output_path>

# Example
python Script\start_cloudflare.py "C:\Users\LENOVO\bin\cloudflared.exe" "http://localhost:5001" "my_tunnel_qr.png"
```

### Features
| Feature | Description |
|---------|-------------|
| **Auto-detection** | Regex captures tunnel URL from cloudflared stdout |
| **QR Generation** | Saves PNG + prints ASCII to terminal |
| **Configurable** | Cloudflared path, target URL, output filename via CLI args |
| **Graceful shutdown** | Ctrl+C terminates tunnel cleanly |
| **Timeout handling** | 30-second timeout if URL not detected |
| **Validation** | Verifies cloudflared binary before launch |

### Sample Output
```
============================================================
  CLOUDFLARE QUICK TUNNEL + QR CODE GENERATOR
  RPI Tactical AI — Mission: Expose Flask UI via Tunnel
============================================================
[OK] cloudflared version: cloudflared version 2026.11.2 (built 2026-11-23T03:41 UTC)
[CMD] C:\Users\LENOVO\bin\cloudflared.exe tunnel --url http://localhost:5001
[INFO] Target local service: http://localhost:5001
------------------------------------------------------------
[WAIT] Waiting for tunnel URL...
------------------------------------------------------------
  2026/12/03 18:45:12 Starting tunnel for http://localhost:5001
  2026/12/03 18:45:13 Tunnel URL: https://random-name.trycloudflare.com
------------------------------------------------------------
[SUCCESS] Tunnel URL captured: https://random-name.trycloudflare.com
------------------------------------------------------------
[OK] QR code saved to: E:\WORK\PROJECT\git\PersonalAssistant\quick_tunnel_qr.png

[QR CODE - TERMINAL]
████████████████████████████████████████
█ ▄▄▄▄▄ █▀▄▀█ █▀▄▀█ █ ▄▄▄▄▄ █
█ █   █ █▀▀▀█ █▀▀▀█ █ █   █ █
█ █▄▄▄█ █ ▀ █ █ ▀ █ █ █▄▄▄█ █
█▄▄▄▄▄▄▄█ █▄▀▄█ █▄▀▄█ █▄▄▄▄▄▄▄█
...

[SCAN] Scan the QR code above with your phone
[LINK] Or open: https://random-name.trycloudflare.com
Press enter once you are done with scanning the QR:
```

---

## 🎯 NEXT ACTION REQUIRED

**GENERAL SSB — PROVIDE DOMAIN DECISION:**

1. **Custom Domain** → Provide `yourdomain.com` and desired subdomain (e.g., `rpi.yourdomain.com`)
2. **Quick Tunnel** → Confirm for immediate ephemeral testing (use `Script\start_cloudflare.py` for QR-enabled automation)
3. **Hybrid** → Deploy both (Quick Tunnel now, Custom Domain when ready)

---

*Generated by RPI Tactical AI — Mission: Cloudflare Tunnel Deployment*
*Last Updated: 2026-12-03*