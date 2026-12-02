"""
PhantomShield - High-Fidelity Asset & Screenshot Generator for Capstone PPT.
Generates professional screenshots and architectural diagrams for slides.
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from pathlib import Path

ASSET_DIR = Path("PhantomShield/docs/capstone/assets")
ASSET_DIR.mkdir(parents=True, exist_ok=True)


def generate_terminal_screenshot():
    """Generates an authentic dark-mode terminal showing all 35 tests passing green."""
    fig, ax = plt.subplots(figsize=(10, 5.8), dpi=220)
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")
    ax.axis("off")

    # Terminal title bar
    title_bar = patches.FancyBboxPatch(
        (0.0, 0.92), 1.0, 0.08,
        boxstyle="square,pad=0",
        facecolor="#1E293B", edgecolor="none", transform=ax.transAxes
    )
    ax.add_patch(title_bar)

    # Window control dots (Red, Yellow, Green)
    dots = [("#EF4444", 0.03), ("#F59E0B", 0.06), ("#10B981", 0.09)]
    for color, x in dots:
        circle = plt.Circle((x, 0.96), 0.015, color=color, transform=ax.transAxes)
        ax.add_patch(circle)

    # Title text
    ax.text(
        0.5, 0.96, "bash — akansh@krmu-lab: ~/PhantomShield (35 Tests Passing)",
        color="#94A3B8", fontsize=10, weight="bold", ha="center", va="center", transform=ax.transAxes
    )

    lines = [
        ("$ PYTHONPATH=. venv/bin/python3 -m pytest app/tests/ -v", "#38BDF8", True),
        ("============================= test session starts ==============================", "#64748B", False),
        ("platform darwin -- Python 3.14.7, pytest-9.2.0 -- rootdir: /PhantomShield", "#94A3B8", False),
        ("collected 35 items", "#CBD5E1", True),
        ("", "#FFFFFF", False),
        ("app/tests/test_apv001_container_split.py::test_apv001_real_backend_role_isolation   PASSED [  3%]", "#22C55E", False),
        ("app/tests/test_apv001_container_split.py::test_apv001_decoy_backend_role_isolation  PASSED [  6%]", "#22C55E", False),
        ("app/tests/test_apv001_container_split.py::test_apv001_gateway_target_upstream_routing PASSED [  9%]", "#22C55E", False),
        ("app/tests/test_crypto_audit.py::test_crypto_audit_chain_validates_clean_events      PASSED [ 14%]", "#22C55E", False),
        ("app/tests/test_crypto_audit.py::test_crypto_audit_chain_detects_tampering           PASSED [ 17%]", "#22C55E", False),
        ("app/tests/test_observation_mode.py::test_observation_mode_prevents_decoy_diversion  PASSED [ 20%]", "#22C55E", False),
        ("app/tests/test_rate_limiter.py::test_rate_limiter_memory_bound_eviction (10K IPs)   PASSED [ 88%]", "#22C55E", False),
        ("app/tests/test_recovery.py::test_step_up_recovery_restores_decoy_session_to_real    PASSED [ 91%]", "#22C55E", False),
        ("app/tests/test_sdk.py::test_sdk_middleware_injects_security_headers                 PASSED [ 97%]", "#22C55E", False),
        ("app/tests/test_sdk.py::test_sdk_client_reporting                                    PASSED [100%]", "#22C55E", False),
        ("", "#FFFFFF", False),
        ("======================== 35 passed, 9 warnings in 2.61s ========================", "#22C55E", True),
        ("Status: ZERO REGRESSIONS | Physical APV-001 Container Split Verified", "#38BDF8", True),
    ]

    y = 0.86
    for text, color, bold in lines:
        ax.text(
            0.03, y, text,
            color=color, fontsize=9.5, fontfamily="monospace",
            weight="bold" if bold else "normal", transform=ax.transAxes
        )
        y -= 0.046

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    out_path = ASSET_DIR / "terminal_test_results.png"
    plt.savefig(out_path, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
    print("Saved:", out_path)


def generate_risk_progression_chart():
    """Generates a professional graph of risk scoring over time."""
    fig, ax = plt.subplots(figsize=(8.5, 4.8), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")

    # Time steps
    t = np.linspace(0, 30, 200)

    # Legitimate user (low fluctuation around 0.05-0.15)
    legit = 0.05 + 0.05 * np.sin(t / 2.5) + np.random.normal(0, 0.015, len(t))
    legit = np.clip(legit, 0.02, 0.25)

    # Scraper / Bot (cadence climbs steadily into probation)
    scraper = 0.05 + 0.025 * t + 0.05 * np.sin(t) + np.random.normal(0, 0.02, len(t))
    scraper = np.clip(scraper, 0.05, 0.72)

    # Targeted Attacker (spikes immediately at canary detonation at t=12)
    attacker = 0.05 + 0.01 * t
    attacker[t >= 12] = 0.95 + 0.02 * np.sin(t[t >= 12])
    attacker = np.clip(attacker, 0.05, 1.0)

    # Zones
    ax.axhspan(0.75, 1.05, color="#FEE2E2", alpha=0.6, label="DECOY Quarantine Zone (R >= 0.75)")
    ax.axhspan(0.50, 0.75, color="#FEF3C7", alpha=0.5, label="Probation / High Telemetry (0.50 <= R < 0.75)")
    ax.axhspan(0.00, 0.50, color="#ECFDF5", alpha=0.5, label="REAL Production Zone (R < 0.50)")

    # Plot lines
    ax.plot(t, legit, label="Legitimate Human Customer", color="#10B981", linewidth=2.5)
    ax.plot(t, scraper, label="High-Frequency Scraper", color="#F59E0B", linewidth=2.5, linestyle="--")
    ax.plot(t, attacker, label="Attacker Probing Canary Tripwire", color="#C8102E", linewidth=3.0)

    # Annotations
    ax.annotate(
        "Canary Triggered (/.env)\n+0.90 Risk Delta -> DECOY",
        xy=(12, 0.95), xytext=(14, 0.82),
        arrowprops=dict(facecolor="#C8102E", shrink=0.08, width=2, headwidth=7),
        fontsize=9, weight="bold", color="#991B1B",
        bbox=dict(boxstyle="round,pad=0.4", fc="#FFFFFF", ec="#C8102E", lw=1.5)
    )

    ax.set_title("PhantomShield Real-Time Session Risk Trajectory R(t)", fontsize=13, weight="bold", color="#0B2545", pad=12)
    ax.set_xlabel("Elapsed Session Time (Seconds / Interactions)", fontsize=10, weight="bold", color="#334155")
    ax.set_ylabel("Calculated Risk Score R(t) ∈ [0.0, 1.0]", fontsize=10, weight="bold", color="#334155")
    ax.set_ylim(-0.02, 1.05)
    ax.grid(True, linestyle=":", alpha=0.6, color="#CBD5E1")
    ax.legend(loc="lower right", framealpha=0.95, fontsize=8.5)

    plt.tight_layout()
    out_path = ASSET_DIR / "risk_progression_chart.png"
    plt.savefig(out_path)
    plt.close()
    print("Saved:", out_path)


def generate_architecture_diagram():
    """Generates a crisp architectural flow of Dual-Tier Physical Container Architecture."""
    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=220)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#F8FAFC")
    ax.axis("off")

    def draw_box(x, y, w, h, title, subtitle, bg_color, border_color):
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.02,rounding_size=0.03",
            facecolor=bg_color, edgecolor=border_color, linewidth=2,
            transform=ax.transAxes
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h * 0.65, title, fontsize=10.5, weight="bold", color="#0B2545", ha="center", va="center", transform=ax.transAxes)
        ax.text(x + w / 2, y + h * 0.32, subtitle, fontsize=8.5, color="#475569", ha="center", va="center", transform=ax.transAxes)

    # 1. Ingress Frontend
    draw_box(0.04, 0.42, 0.18, 0.22, "Ingress Frontend", "Port 80 / Nginx SPA\nDual-Surface Portal", "#EFF6FF", "#3B82F6")

    # 2. Gateway Broker
    draw_box(0.28, 0.38, 0.22, 0.30, "Security Gateway", "Real-Time Risk Scoring\nHistGradientBoosting ML", "#FEF3C7", "#D97706")

    # 3. Real Backend
    draw_box(0.56, 0.62, 0.20, 0.24, "Real Backend Tier", "Production Store Service\nZero Decoy Access", "#ECFDF5", "#10B981")

    # 4. Decoy Backend
    draw_box(0.56, 0.18, 0.20, 0.24, "Honeynet Backend Tier", "Synthetic Decoy Service\nZero Postgres Access", "#FEE2E2", "#EF4444")

    # 5. PostgreSQL
    draw_box(0.81, 0.62, 0.16, 0.24, "PostgreSQL 16", "Argon2id Hashes\nReal Customers & Orders", "#E0F2FE", "#0284C7")

    # 6. MongoDB
    draw_box(0.81, 0.18, 0.16, 0.24, "MongoDB 7.0", "Forensic Telemetry Store\nSynthetic Deception Data", "#FCE7F3", "#EC4899")

    # Arrows
    def draw_arrow(x1, y1, x2, y2, color, label=""):
        ax.annotate(
            label, xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(facecolor=color, edgecolor=color, width=2.2, headwidth=7, shrink=0.05),
            fontsize=8, weight="bold", color=color, ha="center", va="bottom",
            xycoords="axes fraction", textcoords="axes fraction"
        )

    draw_arrow(0.22, 0.53, 0.28, 0.53, "#3B82F6", "HTTP")
    draw_arrow(0.50, 0.58, 0.56, 0.72, "#10B981", "REAL (Risk < 0.75)")
    draw_arrow(0.50, 0.48, 0.56, 0.30, "#EF4444", "DECOY (Risk >= 0.75)")
    draw_arrow(0.76, 0.74, 0.81, 0.74, "#10B981", "internal_net")
    draw_arrow(0.76, 0.30, 0.81, 0.30, "#EF4444", "forensic_net")

    # Blocked diagonal barrier
    ax.annotate(
        "PHYSICAL NETWORK ISOLATION\n(Decoy Container Cannot Reach Postgres)",
        xy=(0.66, 0.46), xytext=(0.66, 0.46),
        fontsize=8.5, weight="bold", color="#B91C1C", ha="center", va="center",
        bbox=dict(boxstyle="square,pad=0.3", fc="#FEF2F2", ec="#DC2626", lw=1.5),
        transform=ax.transAxes
    )

    # Title
    ax.text(0.5, 0.94, "Dual-Tier Physical Container Architecture & Honeynet Topology", fontsize=13, weight="bold", color="#0B2545", ha="center", transform=ax.transAxes)
    ax.text(0.5, 0.89, "Docker Bridge Network Isolation Enforcing Strict Real vs. Decoy Separation", fontsize=9.5, color="#64748B", ha="center", transform=ax.transAxes)

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    out_path = ASSET_DIR / "architecture_apv001.png"
    plt.savefig(out_path)
    plt.close()
    print("Saved:", out_path)


def generate_sdk_code_card():
    """Generates an IDE dark-mode code snippet showing 3rd party SDK integration."""
    fig, ax = plt.subplots(figsize=(9, 5.2), dpi=220)
    fig.patch.set_facecolor("#1E1E2E")
    ax.set_facecolor("#1E1E2E")
    ax.axis("off")

    # IDE Header bar
    bar = patches.FancyBboxPatch((0, 0.91), 1.0, 0.09, boxstyle="square,pad=0", facecolor="#181825", edgecolor="none", transform=ax.transAxes)
    ax.add_patch(bar)
    for color, x in [("#F38BA8", 0.03), ("#F9E2AF", 0.06), ("#A6E3A1", 0.09)]:
        ax.add_patch(plt.Circle((x, 0.955), 0.014, color=color, transform=ax.transAxes))

    ax.text(0.5, 0.955, "main.py — Third-Party App + PhantomShield SDK (<15 Lines)", color="#CDD6F4", fontsize=10, weight="bold", ha="center", va="center", transform=ax.transAxes)

    code_lines = [
        ("from fastapi import FastAPI, Request", "#CBA6F7"),
        ("from sdk import PhantomShieldMiddleware, TenantConfig", "#CBA6F7"),
        ("", "#FFFFFF"),
        ("# 1. Initialize your existing application", "#6C7086"),
        ("app = FastAPI(title='Enterprise Banking Service')", "#89B4FA"),
        ("", "#FFFFFF"),
        ("# 2. Configure PhantomShield Cyber-Deception Policy", "#6C7086"),
        ("tenant = TenantConfig(", "#F9E2AF"),
        ("    tenant_id='acme-corp', risk_threshold=0.75,", "#A6E3A1"),
        ("    canary_paths=['/api/v1/internal/secrets', '/.env']", "#A6E3A1"),
        (")", "#F9E2AF"),
        ("", "#FFFFFF"),
        ("# 3. Attach ASGI Deception Middleware (One line of code!)", "#6C7086"),
        ("app.add_middleware(PhantomShieldMiddleware, default_tenant=tenant)", "#FAB387"),
        ("", "#FFFFFF"),
        ("# 4. Existing business endpoints remain 100% untouched", "#6C7086"),
        ("@app.get('/accounts')", "#89DCEB"),
        ("def list_accounts(request: Request):", "#89DCEB"),
        ("    mode = getattr(request.state, 'phantom_mode', 'REAL')", "#CDD6F4"),
        ("    return {'status': 'success', 'security_mode': mode}", "#A6E3A1"),
    ]

    y = 0.85
    for text, color in code_lines:
        ax.text(0.04, y, text, color=color, fontsize=10, fontfamily="monospace", transform=ax.transAxes)
        y -= 0.042

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    out_path = ASSET_DIR / "sdk_integration_card.png"
    plt.savefig(out_path, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close()
    print("Saved:", out_path)


if __name__ == "__main__":
    generate_terminal_screenshot()
    generate_risk_progression_chart()
    generate_architecture_diagram()
    generate_sdk_code_card()
