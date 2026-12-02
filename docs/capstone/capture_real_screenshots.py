"""
PhantomShield - Real Website Screenshot Capturer using Playwright.
Spawns backend and frontend servers, captures high-resolution screenshots,
and terminates servers cleanly.
"""

import os
import subprocess
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = ROOT / "frontend"
ASSETS_DIR = ROOT / "docs" / "capstone" / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def wait_for_url(url: str, timeout: float = 15.0) -> bool:
    start = time.time()
    while time.time() - start < timeout:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status < 500:
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def main():
    print("Starting PhantomShield Backend on port 8000...")
    backend_env = os.environ.copy()
    backend_env["PYTHONPATH"] = str(ROOT)
    backend_proc = subprocess.Popen(
        [str(ROOT / "venv" / "bin" / "python3"), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT),
        env=backend_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    print("Starting Vite Frontend on port 5173...")
    frontend_proc = subprocess.Popen(
        ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173"],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        print("Waiting for backend (http://127.0.0.1:8000/status)...")
        if not wait_for_url("http://127.0.0.1:8000/status", timeout=12.0):
            print("Warning: backend status timeout")

        print("Waiting for frontend (http://127.0.0.1:5173)...")
        if not wait_for_url("http://127.0.0.1:5173", timeout=15.0):
            print("Warning: frontend timeout")

        print("Launching Playwright to capture real website screenshots...")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900})

            # 1. Real Storefront Home
            print("Capturing 1: Storefront Home...")
            page.goto("http://127.0.0.1:5173/", wait_until="networkidle", timeout=15000)
            time.sleep(1.5)
            page.screenshot(path=str(ASSETS_DIR / "screenshot_storefront_home.png"))
            print("Saved screenshot_storefront_home.png")

            # 2. Store Products Catalog
            print("Capturing 2: Store Products Catalog...")
            try:
                page.goto("http://127.0.0.1:5173/products", wait_until="networkidle", timeout=15000)
                time.sleep(1.5)
                page.screenshot(path=str(ASSETS_DIR / "screenshot_store_catalog.png"))
                print("Saved screenshot_store_catalog.png")
            except Exception as e:
                print("Error capturing catalog:", e)

            # 3. Security Operations Center (SOC) Admin Overview
            print("Capturing 3: SOC Threat Intelligence Dashboard...")
            try:
                page.goto("http://127.0.0.1:5173/ops", wait_until="networkidle", timeout=15000)
                time.sleep(1.5)
                page.screenshot(path=str(ASSETS_DIR / "screenshot_soc_dashboard.png"))
                print("Saved screenshot_soc_dashboard.png")
            except Exception as e:
                print("Error capturing SOC dashboard:", e)

            # 4. SOC Active Sessions
            print("Capturing 4: SOC Active Sessions...")
            try:
                page.goto("http://127.0.0.1:5173/ops/sessions", wait_until="networkidle", timeout=15000)
                time.sleep(1.5)
                page.screenshot(path=str(ASSETS_DIR / "screenshot_soc_sessions.png"))
                print("Saved screenshot_soc_sessions.png")
            except Exception as e:
                print("Error capturing SOC sessions:", e)

            browser.close()
            print("All screenshots successfully captured!")

    finally:
        print("Tearing down server processes...")
        backend_proc.terminate()
        frontend_proc.terminate()
        backend_proc.wait(timeout=3)
        frontend_proc.wait(timeout=3)
        print("Teardown complete.")


if __name__ == "__main__":
    main()
