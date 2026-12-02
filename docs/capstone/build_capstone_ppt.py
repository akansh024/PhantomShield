"""
PhantomShield - Academic Capstone Defense PowerPoint Presentation Generator.
Institution: K.R. Mangalam University (SOET) - School of Engineering & Technology
Subject: Ethical Hacking Lab (Domain 4: Advanced Penetration Testing and Security Hardening Toolkit)
Candidate: Akansh Pandey | Roll No. 2401A30006 | BSc (Hons) Cyber Security
Theme: Academic White (#FFFFFF), Deep Navy Blue (#0B2545), and Crimson Red (#C8102E).
Features: Full widescreen 16:9, native slide fade transitions, PhantomShield & KRMU logos,
          real live website screenshots, custom technical diagrams, zero AI/sprint buzzwords.
"""

from pathlib import Path
import shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml

# Paths
ROOT_DIR = Path(__file__).resolve().parent
ASSET_DIR = ROOT_DIR / "assets"
LOGO_KRMU = ASSET_DIR / "krmu_logo_badge.png"
LOGO_PHANTOM = ASSET_DIR / "phantomshield_logo.png"

# Technical Diagrams & Charts
ARCH_IMG = ASSET_DIR / "architecture_apv001.png"
DETECT_IMG = ASSET_DIR / "detection_pipeline_diagram.png"
RISK_CHART_IMG = ASSET_DIR / "risk_progression_chart.png"
LATENCY_IMG = ASSET_DIR / "latency_realism_chart.png"

# Real Website Screenshots
SCREEN_HOME = ASSET_DIR / "real_website_home.png"
SCREEN_CATALOG = ASSET_DIR / "real_website_catalog.png"
SCREEN_SOC_DASH = ASSET_DIR / "real_website_soc_dashboard.png"
SCREEN_SOC_SESS = ASSET_DIR / "real_website_soc_sessions.png"

OUTPUT_PPTX = ROOT_DIR / "PHANTOMSHIELD_CAPSTONE_PRESENTATION.pptx"

# Color Palette (White, Deep Navy Blue, Crimson Red)
COLOR_WHITE = RGBColor(255, 255, 255)
COLOR_BG_LIGHT = RGBColor(248, 250, 252)       # Crisp #F8FAFC
COLOR_NAVY = RGBColor(11, 37, 69)              # Deep Academic Navy #0B2545
COLOR_NAVY_LIGHT = RGBColor(239, 246, 255)     # Soft blue container #EFF6FF
COLOR_RED = RGBColor(200, 16, 46)              # Crimson Red #C8102E
COLOR_RED_LIGHT = RGBColor(254, 242, 242)      # Soft red container #FEF2F2
COLOR_SLATE_DARK = RGBColor(30, 41, 59)        # Body text #1E293B
COLOR_SLATE_MUTED = RGBColor(100, 116, 139)    # Muted captions #64748B
COLOR_BORDER = RGBColor(226, 232, 240)         # Card borders #E2E8F0
COLOR_GREEN = RGBColor(22, 163, 74)            # Success #16A34A


def create_presentation() -> Presentation:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    return prs


def add_slide_transition(slide, transition_type: str = "fade"):
    """Adds native PowerPoint transition to slide."""
    slide_elem = slide._element
    for child in list(slide_elem):
        if child.tag.endswith("transition"):
            slide_elem.remove(child)
    trans_xml = f'<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:{transition_type}/></p:transition>'
    slide_elem.append(parse_xml(trans_xml))


def add_header(slide, title_text: str, category_tag: str = "ETHICAL HACKING LAB — CAPSTONE DEFENSE"):
    """Adds a clean academic header with PhantomShield & KRMU branding."""
    top_shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
    top_shape.fill.solid()
    top_shape.fill.fore_color.rgb = COLOR_WHITE
    top_shape.line.color.rgb = COLOR_BORDER
    top_shape.line.width = Pt(1)

    # Crimson Red accent line on top edge
    red_stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.06))
    red_stripe.fill.solid()
    red_stripe.fill.fore_color.rgb = COLOR_RED
    red_stripe.line.fill.background()

    # PhantomShield Mini Emblem on Top-Left
    text_left = Inches(0.8)
    if LOGO_PHANTOM.exists():
        slide.shapes.add_picture(str(LOGO_PHANTOM), Inches(0.45), Inches(0.22), height=Inches(0.72))
        text_left = Inches(1.15)

    # Category Tag & Main Title Text
    tx_box = slide.shapes.add_textbox(text_left, Inches(0.16), Inches(8.8), Inches(0.9))
    tf = tx_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p_tag = tf.paragraphs[0]
    p_tag.text = category_tag.upper()
    p_tag.font.size = Pt(9.5)
    p_tag.font.bold = True
    p_tag.font.color.rgb = COLOR_RED

    p_title = tf.add_paragraph()
    p_title.text = title_text
    p_title.font.size = Pt(19.5)
    p_title.font.bold = True
    p_title.font.color.rgb = COLOR_NAVY

    # KRMU Logo on Top-Right
    if LOGO_KRMU.exists():
        slide.shapes.add_picture(str(LOGO_KRMU), Inches(10.25), Inches(0.24), width=Inches(2.45))


def add_footer(slide, page_num: int, total_pages: int = 14):
    """Adds academic footer with student details and slide count."""
    footer_box = slide.shapes.add_textbox(Inches(0.8), Inches(7.12), Inches(11.733), Inches(0.3))
    tf = footer_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p = tf.paragraphs[0]
    p.text = f"PhantomShield | Akansh Pandey (2401A30006) — BSc (Hons) Cyber Security | K.R. Mangalam University  •  Slide {page_num} of {total_pages}"
    p.font.size = Pt(8.5)
    p.font.color.rgb = COLOR_SLATE_MUTED


def add_card(slide, left, top, width, height, title: str, bullets: list[str], accent_color=COLOR_NAVY, bg_color=COLOR_WHITE, font_size=10):
    """Draws a clean, spacious card container with structured bullet points."""
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    card.line.color.rgb = COLOR_BORDER
    card.line.width = Pt(1.2)

    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, Inches(0.06))
    accent.fill.solid()
    accent.fill.fore_color.rgb = accent_color
    accent.line.fill.background()

    tb = slide.shapes.add_textbox(left + Inches(0.22), top + Inches(0.15), width - Inches(0.44), height - Inches(0.28))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p_title = tf.paragraphs[0]
    p_title.text = title
    p_title.font.size = Pt(12.5)
    p_title.font.bold = True
    p_title.font.color.rgb = accent_color
    p_title.space_after = Pt(7)

    for item in bullets:
        p_b = tf.add_paragraph()
        p_b.text = f"•  {item}"
        p_b.font.size = Pt(font_size)
        p_b.font.color.rgb = COLOR_SLATE_DARK
        p_b.space_after = Pt(5.5)


def add_stat_box(slide, left, top, width, height, value_text: str, label_text: str, accent_color=COLOR_RED):
    """Draws a metric highlight card."""
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    box.fill.solid()
    box.fill.fore_color.rgb = COLOR_WHITE
    box.line.color.rgb = COLOR_BORDER
    box.line.width = Pt(1.2)

    tb = slide.shapes.add_textbox(left + Inches(0.1), top + Inches(0.14), width - Inches(0.2), height - Inches(0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p_val = tf.paragraphs[0]
    p_val.alignment = PP_ALIGN.CENTER
    p_val.text = value_text
    p_val.font.size = Pt(21)
    p_val.font.bold = True
    p_val.font.color.rgb = accent_color

    p_lbl = tf.add_paragraph()
    p_lbl.alignment = PP_ALIGN.CENTER
    p_lbl.text = label_text
    p_lbl.font.size = Pt(9.5)
    p_lbl.font.bold = True
    p_lbl.font.color.rgb = COLOR_NAVY


def add_browser_mockup(slide, left, top, width, height, image_path: Path, url_text: str = "https://store.phantomshield.internal"):
    """Renders a clean browser window frame containing a real application screenshot."""
    frame = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    frame.fill.solid()
    frame.fill.fore_color.rgb = RGBColor(241, 245, 249)
    frame.line.color.rgb = COLOR_BORDER
    frame.line.width = Pt(1.2)

    header_h = Inches(0.34)
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, header_h)
    header.fill.solid()
    header.fill.fore_color.rgb = RGBColor(226, 232, 240)
    header.line.fill.background()

    dot_y = top + Inches(0.11)
    dot_colors = [RGBColor(239, 68, 68), RGBColor(245, 158, 11), RGBColor(16, 185, 129)]
    for i, col in enumerate(dot_colors):
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, left + Inches(0.14 + i * 0.16), dot_y, Inches(0.1), Inches(0.1))
        dot.fill.solid()
        dot.fill.fore_color.rgb = col
        dot.line.fill.background()

    addr = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left + Inches(0.7), top + Inches(0.06), width - Inches(0.9), Inches(0.22))
    addr.fill.solid()
    addr.fill.fore_color.rgb = COLOR_WHITE
    addr.line.color.rgb = RGBColor(203, 213, 225)
    addr.line.width = Pt(0.75)

    tf = addr.text_frame
    tf.word_wrap = False
    tf.margin_top = Inches(0.02)
    tf.margin_left = Inches(0.1)
    p = tf.paragraphs[0]
    p.text = f"🔒  {url_text}"
    p.font.size = Pt(8)
    p.font.color.rgb = COLOR_SLATE_MUTED

    img_top = top + header_h
    img_h = height - header_h
    if image_path.exists():
        slide.shapes.add_picture(str(image_path), left, img_top, width=width, height=img_h)


# ==============================================================================
# SLIDE 1: FORMAL TITLE & ACADEMIC CREDENTIALS
# ==============================================================================
def build_slide_1_title(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")

    # Left Crimson Red Accent Bar
    side_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.45), Inches(7.5))
    side_bar.fill.solid()
    side_bar.fill.fore_color.rgb = COLOR_RED
    side_bar.line.fill.background()

    # KRMU Logo Top Right
    if LOGO_KRMU.exists():
        slide.shapes.add_picture(str(LOGO_KRMU), Inches(8.6), Inches(0.6), width=Inches(4.0))

    # University & Department text
    univ_box = slide.shapes.add_textbox(Inches(0.9), Inches(0.6), Inches(7.4), Inches(1.0))
    tf_u = univ_box.text_frame
    tf_u.word_wrap = True
    p_dept = tf_u.paragraphs[0]
    p_dept.text = "K.R. MANGALAM UNIVERSITY  •  GURUGRAM"
    p_dept.font.size = Pt(13)
    p_dept.font.bold = True
    p_dept.font.color.rgb = COLOR_RED

    p_school = tf_u.add_paragraph()
    p_school.text = "School of Engineering & Technology (SOET) — Department of Computer Science"
    p_school.font.size = Pt(11)
    p_school.font.color.rgb = COLOR_SLATE_MUTED

    # Main Project Title Box (Left-Center)
    title_box = slide.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(8.6), Inches(2.9))
    tf_t = title_box.text_frame
    tf_t.word_wrap = True

    p_domain = tf_t.paragraphs[0]
    p_domain.text = "CAPSTONE PROJECT DEFENSE  |  ETHICAL HACKING LAB (DOMAIN 4)"
    p_domain.font.size = Pt(11.5)
    p_domain.font.bold = True
    p_domain.font.color.rgb = COLOR_RED

    p_main = tf_t.add_paragraph()
    p_main.text = "PHANTOMSHIELD"
    p_main.font.size = Pt(48)
    p_main.font.bold = True
    p_main.font.color.rgb = COLOR_NAVY

    p_sub = tf_t.add_paragraph()
    p_sub.text = "Adaptive Post-Authentication Cyber-Deception & Dynamic Honeynet Security Platform"
    p_sub.font.size = Pt(16.5)
    p_sub.font.color.rgb = COLOR_SLATE_DARK

    p_sub2 = tf_t.add_paragraph()
    p_sub2.text = "Domain 4: Advanced Penetration Testing and Security Hardening Toolkit"
    p_sub2.font.size = Pt(12)
    p_sub2.font.bold = True
    p_sub2.font.color.rgb = COLOR_NAVY

    # PhantomShield Official Emblem on Right
    if LOGO_PHANTOM.exists():
        slide.shapes.add_picture(str(LOGO_PHANTOM), Inches(9.95), Inches(1.85), width=Inches(2.35))

    # Student & Academic Metadata Card
    card_meta = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(5.05), Inches(11.5), Inches(1.85))
    card_meta.fill.solid()
    card_meta.fill.fore_color.rgb = COLOR_NAVY_LIGHT
    card_meta.line.color.rgb = COLOR_NAVY
    card_meta.line.width = Pt(1.5)

    tb_m = slide.shapes.add_textbox(Inches(1.2), Inches(5.2), Inches(10.9), Inches(1.55))
    tf_m = tb_m.text_frame
    tf_m.word_wrap = True

    p_m1 = tf_m.paragraphs[0]
    p_m1.text = "Academic Evaluation & Candidate Details"
    p_m1.font.size = Pt(11)
    p_m1.font.bold = True
    p_m1.font.color.rgb = COLOR_RED
    p_m1.space_after = Pt(4)

    p_m2 = tf_m.add_paragraph()
    p_m2.text = "• Presented By: Akansh Pandey   |   Roll Number: 2401A30006"
    p_m2.font.size = Pt(11)
    p_m2.font.bold = True
    p_m2.font.color.rgb = COLOR_NAVY
    p_m2.space_after = Pt(3)

    p_m3 = tf_m.add_paragraph()
    p_m3.text = "• Programme: BSc (Hons) Cyber Security   |   Subject: Ethical Hacking Lab (Domain 4)"
    p_m3.font.size = Pt(10.5)
    p_m3.font.color.rgb = COLOR_SLATE_DARK
    p_m3.space_after = Pt(3)

    p_m4 = tf_m.add_paragraph()
    p_m4.text = "• Core Architecture: Dual-Tier Container Honeynet Isolation, Behavioral Telemetry & Machine Learning Deception"
    p_m4.font.size = Pt(10)
    p_m4.font.bold = True
    p_m4.font.color.rgb = COLOR_NAVY


# ==============================================================================
# SLIDE 2: PROBLEM STATEMENT — THE ASYMMETRY OF MODERN CYBER ATTACKS
# ==============================================================================
def build_slide_2_problem(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "1. Problem Statement: Limitations of Conventional Perimeter Security")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(5.65), Inches(4.35),
        "Why Traditional WAFs & Rate Limiters Fail",
        [
            "Predictable Binary Responses: Returning HTTP 403 Forbidden or 429 Too Many Requests immediately informs automated scanners that their payloads or IPs were flagged.",
            "Rapid Adversary Adaptation: Once blocked, attackers rotate residential proxy pools, spoof User-Agent strings, and throttle request rates below static WAF thresholds.",
            "Severe Customer Friction: Repeated CAPTCHAs and IP bans lock out legitimate shoppers behind shared NAT/university networks while AI vision solvers bypass puzzles.",
            "Zero Threat Intelligence: Dropping malicious connections destroys valuable forensic telemetry about attacker tooling, target endpoints, and exploitation intent.",
        ],
        accent_color=COLOR_RED
    )

    add_card(
        slide, Inches(6.85), Inches(1.4), Inches(5.65), Inches(4.35),
        "Modern Web Application Attack Vectors",
        [
            "Automated Reconnaissance & Fuzzing: Tools like ffuf and gobuster brute-force hidden administrative routes (/.env, /admin, /api/secrets) to map internal architecture.",
            "High-Velocity Inventory Scraping: Distributed bots harvest pricing and product catalogs or hoard cart stock without ever completing legitimate purchases.",
            "Credential Stuffing & Account Takeover: Adversaries replay leaked username/password pairs at low cadence against login endpoints to hijack authenticated accounts.",
            "Timing Side-Channel Attacks: Advanced attackers measure microsecond response latency differences to distinguish real disk-backed databases from naive honeypots.",
        ],
        accent_color=COLOR_NAVY
    )

    banner = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.95), Inches(11.7), Inches(0.95))
    banner.fill.solid()
    banner.fill.fore_color.rgb = COLOR_RED_LIGHT
    banner.line.color.rgb = COLOR_RED
    tb = slide.shapes.add_textbox(Inches(1.0), Inches(6.02), Inches(11.3), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Core Security Thesis: Conventional defenses try to keep attackers out—giving them instant feedback when they fail. PhantomShield inverts attack economics by silently diverting malicious sessions into a realistic synthetic honeynet, wasting attacker resources while protecting production."
    p.font.size = Pt(10.5)
    p.font.bold = True
    p.font.color.rgb = COLOR_NAVY

    add_footer(slide, 2)


# ==============================================================================
# SLIDE 3: PROPOSED SOLUTION — POST-AUTHENTICATION CYBER-DECEPTION
# ==============================================================================
def build_slide_3_solution(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "2. Proposed Solution: Post-Authentication Cyber-Deception")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(3.7), Inches(5.45),
        "1. Silent Honeynet Quarantine",
        [
            "Zero Tell-Tale Error Codes: High-risk sessions never receive 403/429 blocks; instead, they receive realistic HTTP 200 OK responses.",
            "One-Way Escalation Policy: Once session risk crosses 0.75, traffic transitions irreversibly into shadow decoy repositories.",
            "Asymmetric Friction: Attackers waste hours probing synthetic catalogs, fake JWTs, and simulated checkout flows.",
            "Total Asset Isolation: Genuine customer profiles, orders, and PostgreSQL records remain completely unreachable.",
        ],
        accent_color=COLOR_NAVY
    )

    add_card(
        slide, Inches(4.8), Inches(1.4), Inches(3.7), Inches(5.45),
        "2. Multi-Layer Behavioral AI",
        [
            "Zero-False-Positive Canaries: Hidden bait paths (e.g. /.env, /api/secrets) trigger an instant +0.90 risk score spike.",
            "Velocity & Cadence Profiling: Compares Poisson human browsing pauses against linear, low-variance automated script bursts.",
            "HistGradientBoosting ML: Evaluates 15 behavioral session features in 0.28 ms, replacing basic linear models.",
            "Passive Observation Mode: Allows security teams to baseline traffic risk before enforcing active decoy diversion.",
        ],
        accent_color=COLOR_RED
    )

    add_card(
        slide, Inches(8.8), Inches(1.4), Inches(3.7), Inches(5.45),
        "3. Forensic & Recovery Engine",
        [
            "Cryptographic Audit Chaining: Links forensic events with forward HMAC-SHA256 hashes to detect retrospective tampering.",
            "Privacy-Preserving Telemetry: Masks customer PII using keyed HMAC-SHA256 digests prior to MongoDB ingestion.",
            "Real-Time SOC Visibility: Streams live session risk scores, canary strikes, and attacker tooling fingerprints.",
            "Self-Healing Step-Up Recovery: Lets legitimate false-positive users re-verify credentials and return to production.",
        ],
        accent_color=COLOR_NAVY
    )

    add_footer(slide, 3)


# ==============================================================================
# SLIDE 4: SYSTEM ARCHITECTURE — DUAL-TIER PHYSICAL CONTAINER ISOLATION
# ==============================================================================
def build_slide_4_architecture(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "3. System Architecture: Dual-Tier Physical Container Isolation")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.5), Inches(5.45),
        "Network-Level Honeynet Containment",
        [
            "Physical Defense-in-Depth: Production and honeynet services run in separate Docker containers on non-routable bridge networks.",
            "Ingress Gateway Broker: Evaluates session risk in real time and proxies requests to either the Real or Decoy backend without client awareness.",
            "Production Backend (internal_net): Connects exclusively to PostgreSQL 16 (Argon2id credentials, real orders). Zero access to MongoDB or decoy stores.",
            "Honeynet Backend (forensic_net): Connects exclusively to MongoDB 7.0 (synthetic catalog & forensic logs). Zero network route to PostgreSQL.",
            "Exploit Containment: Even if an adversary achieves Remote Code Execution (RCE) inside the decoy container, lateral movement to production is physically blocked.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    if ARCH_IMG.exists():
        slide.shapes.add_picture(str(ARCH_IMG), Inches(5.5), Inches(1.55), width=Inches(7.05))

    add_footer(slide, 4)


# ==============================================================================
# SLIDE 5: MULTI-LAYER THREAT DETECTION & DECISION LIFECYCLE
# ==============================================================================
def build_slide_5_detection(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "4. Multi-Layer Threat Detection & Decision Lifecycle")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.5), Inches(5.45),
        "Four-Layer Inspection Pipeline",
        [
            "Layer 1 — Canary Tripwires: Bait paths seeded in robots.txt and HTML comments (/.env, /hidden_admin). Legitimate users never visit them (+0.90 risk spike).",
            "Layer 2 — Velocity & Cadence: Sliding-window burst tracker (>15 req/3s) and inter-request timing variance backed by a thread-safe 10,000-IP LRU cache.",
            "Layer 3 — 15D Telemetry: Extracts API-to-UI ratios, 404/403 scan error rates, repeated endpoint hits, and action sequence entropy.",
            "Layer 4 — ML Classifier: Histogram-based Gradient Boosting evaluates non-linear feature interactions in 0.28 ms (P99 < 0.65 ms) to assign LOW, PROBATION, or QUARANTINE tiers.",
        ],
        accent_color=COLOR_RED,
        font_size=9.5
    )

    if DETECT_IMG.exists():
        slide.shapes.add_picture(str(DETECT_IMG), Inches(5.5), Inches(1.6), width=Inches(7.05))

    add_footer(slide, 5)


# ==============================================================================
# SLIDE 6: MACHINE LEARNING RISK FORMULATION & TRAJECTORY
# ==============================================================================
def build_slide_6_ml_risk(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "5. Machine Learning Risk Formulation & Session Trajectory")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.8), Inches(5.45),
        "Hybrid Mathematical Risk Scoring",
        [
            "Unified Risk Equation:\nR(t) = min(1.0,  0.65 · R_heuristic + 0.35 · P_ML)",
            "Heuristic Component (α = 0.65):\nCombines deterministic signals: canary hit (+0.90), automated headers (+0.45), velocity burst (+0.35), auth failures (+0.30), and legitimate checkout (-0.20).",
            "Non-Linear ML Component (β = 0.35):\nUpgraded from linear regression to HistGradientBoostingClassifier to capture complex multi-feature attack patterns.",
            "Risk Trajectory Zones:\n• Green (R < 0.50): Authentic human browsing.\n• Amber (0.50 ≤ R < 0.75): Probation & elevated telemetry.\n• Red (R ≥ 0.75): Silent quarantine into DECOY honeynet.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    if RISK_CHART_IMG.exists():
        slide.shapes.add_picture(str(RISK_CHART_IMG), Inches(5.8), Inches(1.55), width=Inches(6.75))

    add_footer(slide, 6)


# ==============================================================================
# SLIDE 7: LIVE SYSTEM — LEGITIMATE CUSTOMER STOREFRONT INTERFACE
# ==============================================================================
def build_slide_7_storefront_home(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "6. Live System: Legitimate Customer Storefront Interface")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.3), Inches(5.45),
        "Production Storefront Experience",
        [
            "Seamless User Experience: Full-featured e-commerce portal offering hardware security keys, encrypted storage, and network appliances.",
            "Zero Friction for Real Users: Legitimate shoppers never encounter intrusive CAPTCHAs, interstitial delays, or false blocks.",
            "Silent Behavioral Telemetry: Lightweight frontend collectors stream anonymized interaction cadence to the gateway asynchronously.",
            "Secure Guest Sessions: Visitors receive HttpOnly session cookies that track shopping state prior to authentication.",
            "PostgreSQL 16 Backing: All authentic product queries, user registrations, and orders execute against isolated production storage.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    add_browser_mockup(
        slide, Inches(5.35), Inches(1.45), Inches(7.18), Inches(4.9),
        SCREEN_HOME, url_text="https://store.phantomshield.internal/shop"
    )

    add_footer(slide, 7)


# ==============================================================================
# SLIDE 8: LIVE SYSTEM — PRODUCT CATALOG & DECOY PARITY
# ==============================================================================
def build_slide_8_storefront_catalog(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "7. Live System: Product Catalog & Decoy Schema Parity")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.3), Inches(5.45),
        "Catalog Browsing & Inventory Protection",
        [
            "Structured Category Filtering: Supports multi-category browsing, search queries, stock availability, and cart operations.",
            "Real vs. Decoy Schema Parity: When a scraper is diverted to DECOY, synthetic JSON payloads mirror real product schemas field-for-field.",
            "Guest-to-User Cart Merging: Cart items added during anonymous browsing merge cleanly into authenticated accounts upon login.",
            "Scraper & Hoarder Containment: Automated inventory hoarders receive synthetic stock reserves, preventing real stock depletion.",
            "Query Payload Inspection: Search parameters are continuously checked for SQL injection and path traversal probes.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    add_browser_mockup(
        slide, Inches(5.35), Inches(1.45), Inches(7.18), Inches(4.9),
        SCREEN_CATALOG, url_text="https://store.phantomshield.internal/shop/products"
    )

    add_footer(slide, 8)


# ==============================================================================
# SLIDE 9: LIVE SYSTEM — SECURITY OPERATIONS CENTER (SOC) DASHBOARD
# ==============================================================================
def build_slide_9_soc_dashboard(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "8. Live System: Security Operations Center (SOC) Threat Dashboard")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.3), Inches(5.45),
        "Real-Time Threat Visibility",
        [
            "Live Fleet Risk Gauges: Monitors average session risk scores, active honeynet diversions, and real-time traffic health.",
            "Canary Detonation Alerts: Highlights instant tripwire hits (/.env, /admin, /api/secrets) across active client sessions.",
            "Tiered Classification Metrics: Categorizes traffic into LOW, PROBATION, and QUARANTINE buckets for rapid analyst triage.",
            "Non-Blocking Telemetry Pipeline: Asynchronous event ingestion ensures SOC monitoring never degrades storefront latency.",
            "Strict Access Control: Protected by verified admin tokens, role-based authorization, and clearance checks.",
        ],
        accent_color=COLOR_RED,
        font_size=9.5
    )

    add_browser_mockup(
        slide, Inches(5.35), Inches(1.45), Inches(7.18), Inches(4.9),
        SCREEN_SOC_DASH, url_text="https://soc.phantomshield.internal/dashboard"
    )

    add_footer(slide, 9)


# ==============================================================================
# SLIDE 10: LIVE SYSTEM — THREAT TRACKING & FORENSIC SESSIONS
# ==============================================================================
def build_slide_10_soc_sessions(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "9. Live System: Threat Tracking & Forensic Sessions")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.3), Inches(5.45),
        "Forensic Session Investigation",
        [
            "Per-Session Attribution: Displays session IDs, masked client identifiers, originating IPs, and active routing state (REAL vs. DECOY).",
            "Tooling & Probe Fingerprints: Logs exact canary endpoints struck and automated scanner signatures (e.g. ffuf, sqlmap, curl).",
            "Risk Evolution Timeline: Enables analysts to inspect how individual probes escalated a session from normal browsing to quarantine.",
            "Tamper-Evident Audit Records: Every forensic event stored in MongoDB is linked via forward HMAC-SHA256 hash chaining.",
            "Adversary Dwell-Time Tracking: Measures how long trapped attackers continue interacting with synthetic decoy endpoints.",
        ],
        accent_color=COLOR_RED,
        font_size=9.5
    )

    add_browser_mockup(
        slide, Inches(5.35), Inches(1.45), Inches(7.18), Inches(4.9),
        SCREEN_SOC_SESS, url_text="https://soc.phantomshield.internal/dashboard/sessions"
    )

    add_footer(slide, 10)


# ==============================================================================
# SLIDE 11: DECOY REALISM — DEFEATING TIMING SIDE-CHANNEL ANALYSIS
# ==============================================================================
def build_slide_11_realism(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "10. Decoy Realism: Defeating Timing Side-Channel Analysis")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(4.6), Inches(5.45),
        "Eliminating Honeypot Fingerprints",
        [
            "The Timing Side-Channel Risk: Authentic disk-backed PostgreSQL queries take 8–25 ms, whereas naive in-memory honeypots respond in < 2 ms. Attackers measure latency variance to detect traps.",
            "Why Static Delays Fail: Fixed sleep(0.05) delays create unnatural spikes that automated scanners flag immediately.",
            "Dynamic Rolling Latency Profiler: Continuously tracks the 90th percentile (P90) latency of real database transactions.",
            "Adaptive Padding & Gaussian Jitter: Decoy responses sleep for max(0.0, P90_real - elapsed) plus microsecond jitter, overlapping real latency distributions.",
            "Mode-Agnostic Frontend: Client JavaScript has zero awareness of REAL vs. DECOY routing, preventing client-side inspection leaks.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    if LATENCY_IMG.exists():
        slide.shapes.add_picture(str(LATENCY_IMG), Inches(5.65), Inches(1.65), width=Inches(6.85))

    add_footer(slide, 11)


# ==============================================================================
# SLIDE 12: OPERATIONAL SECURITY — SELF-HEALING RECOVERY & FORENSIC INTEGRITY
# ==============================================================================
def build_slide_12_recovery_resilience(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "11. Operational Security: Recovery & Forensic Integrity")

    add_stat_box(slide, Inches(0.8), Inches(1.4), Inches(2.7), Inches(1.2), "10,000 IPs", "Bounded LRU Memory", COLOR_NAVY)
    add_stat_box(slide, Inches(3.8), Inches(1.4), Inches(2.7), Inches(1.2), "Non-Blocking", "Shielded Forensic I/O", COLOR_GREEN)
    add_stat_box(slide, Inches(6.8), Inches(1.4), Inches(2.7), Inches(1.2), "HMAC-SHA256", "Forward Hash Chain", COLOR_NAVY)
    add_stat_box(slide, Inches(9.8), Inches(1.4), Inches(2.7), Inches(1.2), "Step-Up Auth", "False-Positive Recovery", COLOR_RED)

    add_card(
        slide, Inches(0.8), Inches(2.8), Inches(5.65), Inches(4.05),
        "Self-Healing False-Positive Recovery",
        [
            "Protecting Legitimate Users: Human users on shared NATs or aggressive browser extensions who accidentally trigger anomalies can recover without support tickets.",
            "Step-Up Verification (/api/auth/step-up-recovery): Validates primary user credentials directly against authentic PostgreSQL records.",
            "Safe Session De-Escalation: Upon verification, resets risk score to 0.05, clears suspicion flags, restores routing_state = 'REAL', and rotates the session token.",
            "Session Fixation Prevention: Mandatory token rotation ensures attackers cannot pin a victim's session across trust boundaries.",
        ],
        accent_color=COLOR_RED,
        font_size=9.5
    )

    add_card(
        slide, Inches(6.85), Inches(2.8), Inches(5.65), Inches(4.05),
        "Cryptographic Audit Chain & Memory Resilience",
        [
            "Forward-Secure Hash Chaining: Every forensic log entry computes H_i = HMAC-SHA256(H_{i-1} : CanonicalPayload), binding logs sequentially.",
            "Tamper Detection: Modifying, deleting, or reordering any historical record breaks all subsequent signatures—surfaced immediately during audit verification.",
            "Bounded Rate-Limiter State: Uses a thread-safe OrderedDict capped at 10,000 tracked IPs with O(1) LRU eviction to prevent memory exhaustion DoS.",
            "Fault-Tolerant Logging: Storage I/O errors are caught in non-blocking guards so disk or database saturation never disrupts customer checkout.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    add_footer(slide, 12)


# ==============================================================================
# SLIDE 13: ETHICAL HACKING LAB — CONTROLLED PENETRATION TESTING
# ==============================================================================
def build_slide_13_attack_scenarios(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "12. Ethical Hacking Lab: Controlled Penetration Testing Scenarios")

    scenarios = [
        ("Scenario 1: Automated Directory Fuzzing (ffuf, gobuster, dirsearch)", "Attack Method: Brute-forcing sensitive paths (/.env, /wp-config.php, /hidden_admin) to discover misconfigurations.\nPhantomShield Defense: Canary detector trips instantly (+0.90 risk delta). Session is quarantined into DECOY with realistic 200 OK responses while every probe is logged to MongoDB.", COLOR_RED),
        ("Scenario 2: High-Velocity Inventory Scraping & Cart Hoarding", "Attack Method: Multithreaded scripts querying catalog endpoints at >20 req/sec with zero human reading pauses.\nPhantomShield Defense: Sliding-window profiler and 15D ML classifier detect low interval variance. Traffic diverts silently to synthetic inventory with P90 latency padding.", COLOR_NAVY),
        ("Scenario 3: Credential Stuffing & Account Takeover (ATO)", "Attack Method: Spraying leaked credential lists against /api/auth/login to hijack genuine customer accounts.\nPhantomShield Defense: Repeated auth failures escalate risk into DECOY. Attackers receive synthetic JWTs (fake_user_id) and simulated order confirmations without touching real accounts.", COLOR_RED),
        ("Scenario 4: Anti-Forensics & Audit Log Tampering", "Attack Method: Post-exploitation attempt to alter or delete forensic records to erase attacker IP traces.\nPhantomShield Defense: Forward HMAC-SHA256 hash chain verification immediately detects the broken link, pinpointing the exact tampered record index and timestamp.", COLOR_NAVY),
    ]

    top = Inches(1.4)
    for title, desc, col in scenarios:
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), top, Inches(11.7), Inches(1.26))
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_WHITE
        card.line.color.rgb = COLOR_BORDER
        card.line.width = Pt(1.2)

        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), top, Inches(0.12), Inches(1.26))
        bar.fill.solid()
        bar.fill.fore_color.rgb = col
        bar.line.fill.background()

        tb = slide.shapes.add_textbox(Inches(1.1), top + Inches(0.1), Inches(11.2), Inches(1.08))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        p1 = tf.paragraphs[0]
        p1.text = title
        p1.font.size = Pt(11.5)
        p1.font.bold = True
        p1.font.color.rgb = col
        p1.space_after = Pt(2)

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(9.5)
        p2.font.color.rgb = COLOR_SLATE_DARK

        top += Inches(1.38)

    add_footer(slide, 13)


# ==============================================================================
# SLIDE 14: CONCLUSION, ACADEMIC RELEVANCE & VIVA VOCE
# ==============================================================================
def build_slide_14_conclusion(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_slide_transition(slide, "fade")
    add_header(slide, "13. Conclusion, Academic Relevance & Future Scope")

    add_card(
        slide, Inches(0.8), Inches(1.4), Inches(3.7), Inches(4.35),
        "Key Technical Contributions",
        [
            "Active Cyber-Deception: Replaces binary 403/429 blocking with silent, high-fidelity honeynet containment.",
            "Dual-Tier Physical Isolation: Docker bridge separation guarantees decoy compromises cannot reach PostgreSQL.",
            "Sub-Millisecond ML: HistGradientBoosting evaluates 15 behavioral features in 0.28 ms.",
            "Side-Channel Immunity: Dynamic P90 latency padding neutralizes differential timing attacks.",
            "Self-Healing Recovery: Step-up authentication safely restores false-positive human sessions.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    add_card(
        slide, Inches(4.8), Inches(1.4), Inches(3.7), Inches(4.35),
        "Academic & Lab Alignment",
        [
            "Domain 4 Fulfillment: Directly addresses Advanced Penetration Testing and Security Hardening Toolkit objectives.",
            "Full-Spectrum Defense: Validated against fuzzing, scraping, credential stuffing, and anti-forensic tampering.",
            "Known Limitations: Shared-NAT IP heuristics, synthetic lab dataset scope, and single-host Docker deployment.",
            "Live Demonstration: Complete working e-commerce storefront paired with real-time SOC threat monitoring.",
        ],
        accent_color=COLOR_RED,
        font_size=9.5
    )

    add_card(
        slide, Inches(8.8), Inches(1.4), Inches(3.7), Inches(4.35),
        "Future Research Roadmap",
        [
            "Dynamic Honeytokens: Injecting canary AWS keys and synthetic credentials that alert on external reuse.",
            "Autonomous Framework Mimicry: Dynamically emulating WordPress or Spring Boot responses when probed by scanners.",
            "Adversary Campaign Clustering: Grouping distributed proxy botnets using unsupervised density clustering.",
            "Independent Benchmarking: Evaluating classifier generalization on large-scale public web attack datasets.",
        ],
        accent_color=COLOR_NAVY,
        font_size=9.5
    )

    banner = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.95), Inches(11.7), Inches(0.95))
    banner.fill.solid()
    banner.fill.fore_color.rgb = COLOR_NAVY_LIGHT
    banner.line.color.rgb = COLOR_NAVY
    banner.line.width = Pt(1.5)

    tb = slide.shapes.add_textbox(Inches(1.0), Inches(6.04), Inches(11.3), Inches(0.78))
    tf = tb.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "Thank You! Questions & Live System Demonstration (Viva Voce)"
    p.font.size = Pt(15.5)
    p.font.bold = True
    p.font.color.rgb = COLOR_RED

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = "Akansh Pandey  |  Roll No. 2401A30006  |  BSc (Hons) Cyber Security  |  K.R. Mangalam University"
    p2.font.size = Pt(10.5)
    p2.font.bold = True
    p2.font.color.rgb = COLOR_NAVY

    add_footer(slide, 14)


def main():
    print("Building PhantomShield Academic Capstone Presentation...")
    prs = create_presentation()

    build_slide_1_title(prs)
    build_slide_2_problem(prs)
    build_slide_3_solution(prs)
    build_slide_4_architecture(prs)
    build_slide_5_detection(prs)
    build_slide_6_ml_risk(prs)
    build_slide_7_storefront_home(prs)
    build_slide_8_storefront_catalog(prs)
    build_slide_9_soc_dashboard(prs)
    build_slide_10_soc_sessions(prs)
    build_slide_11_realism(prs)
    build_slide_12_recovery_resilience(prs)
    build_slide_13_attack_scenarios(prs)
    build_slide_14_conclusion(prs)

    prs.save(OUTPUT_PPTX)
    print(f"Presentation saved successfully to: {OUTPUT_PPTX}")

    root_output = ROOT_DIR.parents[2] / "PHANTOMSHIELD_CAPSTONE_PRESENTATION.pptx"
    shutil.copy2(OUTPUT_PPTX, root_output)
    print(f"Presentation copied to workspace root: {root_output}")


if __name__ == "__main__":
    main()
