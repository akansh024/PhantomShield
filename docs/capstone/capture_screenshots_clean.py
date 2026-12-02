"""
Capture authentic, high-resolution website screenshots using Playwright.
Seeds live test activity so Storefront and SOC Dashboard are populated with real data.
"""

import os
import sys
import time
import subprocess
import json
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = ROOT / "docs" / "capstone" / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

RUNNER_CODE = """
import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from app.main import app

dist_path = Path("frontend/dist")

assets_path = dist_path / "assets"
if assets_path.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_path)), name="assets")

@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="API route not found")
    index_file = dist_path / "index.html"
    return FileResponse(index_file)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8088, log_level="warning")
"""

runner_path = ROOT / "temp_screenshot_server.py"
runner_path.write_text(RUNNER_CODE, encoding="utf-8")

print("Starting unified PhantomShield server on port 8088...")
env = os.environ.copy()
env["PYTHONPATH"] = str(ROOT)
proc = subprocess.Popen(
    [str(ROOT / "venv" / "bin" / "python3"), str(runner_path)],
    cwd=str(ROOT),
    env=env,
)

time.sleep(2.5)

try:
    # 1. Authenticate with admin API to retrieve token
    print("Authenticating operator against /api/admin/login...")
    login_req = urllib.request.Request(
        "http://127.0.0.1:8088/api/admin/login",
        data=json.dumps({"operator_id": "phantom_07", "passcode": "admin123"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    admin_token = ""
    try:
        with urllib.request.urlopen(login_req) as r:
            data = json.loads(r.read().decode())
            admin_token = data.get("access_token", "")
            print("Successfully acquired admin token!")
    except Exception as e:
        print("Admin login error:", e)

    # 2. Simulate attacker traffic so dashboard has live sessions
    print("Simulating attacker traffic to populate threat meters...")
    try:
        urllib.request.urlopen("http://127.0.0.1:8088/api/store/products?category=hidden_admin")
        urllib.request.urlopen("http://127.0.0.1:8088/robots.txt")
        urllib.request.urlopen("http://127.0.0.1:8088/api/store/products?limit=10")
    except Exception:
        pass

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        # Inject admin token into localStorage before loading dashboard
        if admin_token:
            page.goto("http://127.0.0.1:8088/")
            page.evaluate(f"""() => {{
                localStorage.setItem("admin_token", "{admin_token}");
                localStorage.setItem("admin_clearance", "verified");
                localStorage.setItem("admin_name", "Phantom Commander");
            }}""")

        # 1. Storefront Home (/shop)
        print("Capturing: Storefront Home...")
        page.goto("http://127.0.0.1:8088/shop", wait_until="load")
        time.sleep(2.0)
        page.screenshot(path=str(ASSETS_DIR / "real_website_home.png"))
        print("Saved real_website_home.png")

        # 2. Store Products Catalog (/shop/products)
        print("Capturing: Store Products Catalog...")
        page.goto("http://127.0.0.1:8088/shop/products", wait_until="load")
        time.sleep(2.0)
        page.screenshot(path=str(ASSETS_DIR / "real_website_catalog.png"))
        print("Saved real_website_catalog.png")

        # 3. Security Operations Center (SOC) Admin Overview (/dashboard)
        print("Capturing: SOC Threat Intelligence Dashboard...")
        page.goto("http://127.0.0.1:8088/dashboard", wait_until="load")
        time.sleep(2.5)
        page.screenshot(path=str(ASSETS_DIR / "real_website_soc_dashboard.png"))
        print("Saved real_website_soc_dashboard.png")

        # 4. Attacker Sessions & Threat Forensics (/dashboard/sessions)
        print("Capturing: SOC Active Sessions...")
        page.goto("http://127.0.0.1:8088/dashboard/sessions", wait_until="load")
        time.sleep(2.5)
        page.screenshot(path=str(ASSETS_DIR / "real_website_soc_sessions.png"))
        print("Saved real_website_soc_sessions.png")

        browser.close()
        print("All authentic website screenshots successfully captured!")

finally:
    proc.terminate()
    proc.wait()
    if runner_path.exists():
        runner_path.unlink()
    print("Server cleanly shut down.")
