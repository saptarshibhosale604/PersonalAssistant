#!/usr/bin/env python3
"""
Cloudflare Quick Tunnel QR Code Generator
==========================================
Runs: C:\\Users\\LENOVO\\bin\\cloudflared.exe tunnel --url http://localhost:5001/
Captures the ephemeral trycloudflare.com URL and generates a QR code for easy scanning.

Author: RPI Tactical AI
Mission: Expose Flask Web UI (port 5001/) via Cloudflare Quick Tunnel + QR Code
"""

import subprocess
import re
import sys
import time
import threading
import queue
import os
from pathlib import Path

# Third-party imports (install via: pip install qrcode[pil] pillow)
try:
    import qrcode
    from PIL import Image
except ImportError:
    print("[ERROR] Missing dependencies. Install with:")
    print("  pip install qrcode[pil] pillow")
    sys.exit(1)


class CloudflareQuickTunnelQR:
    """Manages Cloudflare Quick Tunnel and QR code generation."""

    def __init__(
        self,
        cloudflared_path: str = r"C:\\Users\\LENOVO\\bin\\cloudflared.exe",
        local_url: str = "http://localhost:5001/",
        qr_output_path: str = "quick_tunnel_qr.png",
        qr_scale: int = 10,
        qr_border: int = 4,
    ):
        self.cloudflared_path = cloudflared_path
        self.local_url = local_url
        self.qr_output_path = qr_output_path
        self.qr_scale = qr_scale
        self.qr_border = qr_border

        self.tunnel_url = None
        self.process = None
        self.output_queue = queue.Queue()
        self.running = False

        # Regex to capture the trycloudflare.com URL from cloudflared output
        self.url_pattern = re.compile(
            r"https?://[a-zA-Z0-9\-]+\.trycloudflare\.com"
        )

    def validate_cloudflared(self) -> bool:
        """Verify cloudflared binary exists and is executable."""
        if not os.path.exists(self.cloudflared_path):
            print(f"[ERROR] cloudflared not found at: {self.cloudflared_path}")
            return False

        try:
            result = subprocess.run(
                [self.cloudflared_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                print(f"[OK] cloudflared version: {result.stdout.strip()}")
                return True
            else:
                print(f"[ERROR] cloudflared version check failed: {result.stderr}")
                return False
        except Exception as e:
            print(f"[ERROR] Failed to execute cloudflared: {e}")
            return False

    def read_output(self, stream, prefix: str):
        """Read output from subprocess stream and put into queue."""
        try:
            for line in iter(stream.readline, ""):
                if not self.running:
                    break
                line = line.rstrip("\n\r")
                if line:
                    self.output_queue.put((prefix, line))
        except Exception:
            pass
        finally:
            stream.close()

    def extract_tunnel_url(self, line: str) -> str | None:
        """Extract trycloudflare.com URL from cloudflared output line."""
        match = self.url_pattern.search(line)
        if match:
            return match.group(0)
        return None

    def generate_qr_code(self, url: str) -> bool:
        """Generate QR code image from URL."""
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=self.qr_scale,
                border=self.qr_border,
            )
            qr.add_data(url)
            qr.make(fit=True)

            img = qr.make_image(fill_color="black", back_color="white")
            img.save(self.qr_output_path)

            print(f"[OK] QR code saved to: {os.path.abspath(self.qr_output_path)}")
            return True
        except Exception as e:
            print(f"[ERROR] Failed to generate QR code: {e}")
            return False

    def display_qr_terminal(self, url: str):
        """Display QR code in terminal (ASCII)."""
        try:
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_M,
                box_size=1,
                border=2,
            )
            qr.add_data(url)
            qr.make(fit=True)

            # Print ASCII QR to terminal
            qr.print_ascii(invert=True)
        except Exception:
            pass

    def run(self) -> int:
        """Main execution loop."""
        print("=" * 60)
        print("  CLOUDFLARE QUICK TUNNEL + QR CODE GENERATOR")
        print("  RPI Tactical AI — Mission: Expose Flask UI via Tunnel")
        print("=" * 60)

        # Validate cloudflared
        if not self.validate_cloudflared():
            return 1

        # Build command
        cmd = [self.cloudflared_path, "tunnel", "--url", self.local_url]
        print(f"[CMD] {' '.join(cmd)}")
        print(f"[INFO] Target local service: {self.local_url}")
        print("-" * 60)

        try:
            # Start cloudflared process
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,  # Merge stderr into stdout
                text=True,
                bufsize=1,  # Line buffered
                encoding="utf-8",
                errors="replace",
            )

            self.running = True

            # Start output reader thread
            reader_thread = threading.Thread(
                target=self.read_output,
                args=(self.process.stdout, "OUT"),
                daemon=True,
            )
            reader_thread.start()

            print("[WAIT] Waiting for tunnel URL...")
            print("-" * 60)

            # Process output lines
            url_found = False
            start_time = time.time()
            timeout = 30  # seconds

            while self.running and (time.time() - start_time) < timeout:
                try:
                    prefix, line = self.output_queue.get(timeout=0.5)
                    print(f"  {line}")

                    # Try to extract tunnel URL
                    if not url_found:
                        tunnel_url = self.extract_tunnel_url(line)
                        if tunnel_url:
                            self.tunnel_url = tunnel_url
                            url_found = True
                            print("-" * 60)
                            print(f"[SUCCESS] Tunnel URL captured: {self.tunnel_url}")
                            print("-" * 60)

                            # Generate QR code
                            if self.generate_qr_code(self.tunnel_url):
                                print("\n[QR CODE - TERMINAL]")
                                self.display_qr_terminal(self.tunnel_url)
                                print(f"\n[SCAN] Scan the QR code above with your phone")
                                print(f"[LINK] Or open: {self.tunnel_url}")
                                input("Press enter once you are done with scanning the QR: ")
                                print("-" * 60)

                except queue.Empty:
                    continue
                except KeyboardInterrupt:
                    print("\n[INTERRUPT] Received Ctrl+C")
                    break

            if not url_found:
                print("[ERROR] Timeout: No tunnel URL detected within 30 seconds")
                print("[HINT] Check if Flask is running on port 5001")
                return 1

            # Keep running until interrupted
            print("\n[STATUS] Tunnel active. Press Ctrl+C to stop.")
            print("-" * 60)

            # Wait for process to complete or interrupt
            try:
                self.process.wait()
            except KeyboardInterrupt:
                print("\n[SHUTDOWN] Stopping tunnel...")

        except FileNotFoundError:
            print(f"[ERROR] cloudflared not found at: {self.cloudflared_path}")
            return 1
        except Exception as e:
            print(f"[ERROR] Unexpected error: {e}")
            return 1
        finally:
            self.running = False
            if self.process and self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.process.kill()

        return 0


def main():
    """Entry point."""
    # Configuration - modify these if needed
    CLOUDFLARED_PATH = r"C:\\Users\\LENOVO\\bin\\cloudflared.exe"
    LOCAL_URL = "http://localhost:5001/"
    QR_OUTPUT = "quick_tunnel_qr.png"

    # Allow command-line overrides
    if len(sys.argv) > 1:
        CLOUDFLARED_PATH = sys.argv[1]
    if len(sys.argv) > 2:
        LOCAL_URL = sys.argv[2]
    if len(sys.argv) > 3:
        QR_OUTPUT = sys.argv[3]

    tunnel = CloudflareQuickTunnelQR(
        cloudflared_path=CLOUDFLARED_PATH,
        local_url=LOCAL_URL,
        qr_output_path=QR_OUTPUT,
    )

    return tunnel.run()


if __name__ == "__main__":
    sys.exit(main())