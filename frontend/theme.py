"""
Commerce360 Design System (Section 33-35):
- Unified dark commerce-intelligence terminal theme with subtle radial ambient gradients
- Industry-aware & per-company brand accent re-skinning
- Poppins headings, Inter UI/tabular numbers, JetBrains Mono badges
- Data-class badge colors, Plotly dark template & fallback circular logos
"""
from __future__ import annotations

import base64
from typing import Dict, List, Optional

import plotly.graph_objects as go

import config

INDUSTRY_THEME: Dict[str, Dict[str, str]] = {
    "Food Delivery": {"accent": "#FC8019", "secondary": "#E23744", "logo": "assets/logos/commerce360.png"},
    "Quick Commerce": {"accent": "#22C55E", "secondary": "#F8CB46", "logo": "assets/logos/commerce360.png"},
    "E-Commerce": {"accent": "#3B82F6", "secondary": "#FF9900", "logo": "assets/logos/commerce360.png"},
    "Mobility": {"accent": "#06B6D4", "secondary": "#276EF1", "logo": "assets/logos/commerce360.png"},
    "A/B Testing": {"accent": "#A855F7", "secondary": "#4F8CFF", "logo": "assets/logos/commerce360.png"},
    "AI Analyst": {"accent": "#10B981", "secondary": "#4F8CFF", "logo": "assets/logos/commerce360.png"},
}

COMPANY_THEME: Dict[str, Dict[str, str]] = {
    "Zomato": {"accent": "#E23744", "secondary": "#7F1D1D", "logo": "assets/logos/zomato.png"},
    "Swiggy": {"accent": "#FC8019", "secondary": "#3D4152", "logo": "assets/logos/swiggy.png"},
    "magicpin": {"accent": "#E6007E", "secondary": "#4C1D95", "logo": "assets/logos/magicpin.png"},
    "EatSure": {"accent": "#E8442A", "secondary": "#7C2D12", "logo": "assets/logos/eatsure.png"},
    "Domino's India": {"accent": "#006491", "secondary": "#E31837", "logo": "assets/logos/dominos.png"},
    "Pizza Hut India": {"accent": "#EE3124", "secondary": "#7F1D1D", "logo": "assets/logos/pizzahut.png"},
    "Blinkit": {"accent": "#F8CB46", "secondary": "#0C831F", "logo": "assets/logos/blinkit.png"},
    "Zepto": {"accent": "#FF3269", "secondary": "#5B2A86", "logo": "assets/logos/zepto.png"},
    "Swiggy Instamart": {"accent": "#FC8019", "secondary": "#5E2CA5", "logo": "assets/logos/instamart.png"},
    "Amazon India": {"accent": "#FF9900", "secondary": "#232F3E", "logo": "assets/logos/amazon.png"},
    "Flipkart": {"accent": "#2874F0", "secondary": "#FFE500", "logo": "assets/logos/flipkart.png"},
    "Meesho": {"accent": "#F43397", "secondary": "#9F2089", "logo": "assets/logos/meesho.png"},
    "Uber": {"accent": "#276EF1", "secondary": "#1E293B", "logo": "assets/logos/uber.png"},
    "Ola": {"accent": "#C6D72D", "secondary": "#14532D", "logo": "assets/logos/ola.png"},
    "Rapido": {"accent": "#FFD400", "secondary": "#1E293B", "logo": "assets/logos/rapido.png"},
}

DEFAULT_THEME: Dict[str, str] = {
    "accent": "#4F8CFF",
    "secondary": "#22C55E",
    "logo": "assets/logos/commerce360.png",
}

LIGHT_ACCENTS = {"#F8CB46", "#C6D72D", "#FFD400", "#FF9900", "#FFE500"}

COMPETITOR_PALETTE: List[str] = ["#6B7694", "#8B95AD", "#A9B3CC", "#475569", "#64748B"]


def contrast_text_for(hex_color: str) -> str:
    """Return #0B1020 for light accents (yellow/lime/amber) and #FFFFFF for dark accents."""
    return "#0B1020" if hex_color.upper() in LIGHT_ACCENTS else "#FFFFFF"


def get_theme(company: Optional[str] = None, industry: Optional[str] = None) -> Dict[str, str]:
    if company and company in COMPANY_THEME:
        base = dict(COMPANY_THEME[company])
    elif industry and industry in INDUSTRY_THEME:
        base = dict(INDUSTRY_THEME[industry])
    else:
        base = dict(DEFAULT_THEME)
    base["text_on_accent"] = contrast_text_for(base["accent"])
    return base


def data_class_badge_html(data_class: str) -> str:
    """Render a JetBrains Mono pill badge for a record's data_class."""
    meta = config.DATA_CLASSES.get(
        data_class,
        {"label": data_class, "color": "#94A3B8", "description": ""},
    )
    color = meta["color"]
    desc = meta["description"]
    return (
        f"<span class='c360-badge' title='{desc}' "
        f"style='color:{color}; border-color:{color}55; background:{color}18;'>"
        f"{meta['label']}</span>"
    )


def logo_html(company: Optional[str] = None, size_px: int = 40, industry: Optional[str] = None) -> str:
    """Render company logo image if present, or accent-colored circular initial fallback."""
    t = get_theme(company=company, industry=industry)
    label = company or "Commerce360"
    logo_file = config.BASE_DIR / t["logo"]
    if logo_file.exists() and logo_file.is_file():
        ext = logo_file.suffix.lstrip(".").lower() or "png"
        mime = "svg+xml" if ext == "svg" else ext
        b64 = base64.b64encode(logo_file.read_bytes()).decode("ascii")
        return (
            f"<div style='width:{size_px}px;height:{size_px}px;border-radius:10px;"
            f"border:2px solid {t['accent']};display:inline-flex;align-items:center;"
            f"justify-content:center;overflow:hidden;background:#121A2F;"
            f"box-shadow:0 0 14px {t['accent']}33;'>"
            f"<img src='data:image/{mime};base64,{b64}' alt='{label}' "
            f"style='width:100%;height:100%;object-fit:contain;padding:4px;'/></div>"
        )
    initial = label[0].upper()
    fg = t["text_on_accent"]
    return (
        f"<div style='width:{size_px}px;height:{size_px}px;border-radius:999px;"
        f"background:linear-gradient(135deg, {t['accent']}, {t['secondary']});color:{fg};"
        f"font-family:Poppins,sans-serif;font-weight:700;font-size:{int(size_px*0.48)}px;"
        f"display:inline-flex;align-items:center;justify-content:center;border:2px solid {t['accent']};"
        f"box-shadow:0 0 14px {t['accent']}44;flex-shrink:0;'>{initial}</div>"
    )


def apply_company_theme(
    st,
    company: Optional[str] = None,
    industry: Optional[str] = None,
) -> Dict[str, str]:
    """Inject Commerce360 dark commerce-intelligence CSS with industry/company-specific ambient theme."""
    t = get_theme(company=company, industry=industry)
    accent = t["accent"]
    secondary = t["secondary"]
    btn_text = t["text_on_accent"]

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@600;700&family=JetBrains+Mono:wght@500;600&display=swap');
        :root {{
            --accent: {accent};
            --secondary: {secondary};
            --btn-text: {btn_text};
            --bg: #070B16;
            --card: rgba(18, 26, 47, 0.88);
            --card-hover: rgba(26, 36, 64, 0.96);
            --border: #26314F;
            --text: #F1F5F9;
            --muted: #94A3B8;
            --pos: #22C55E;
            --neg: #EF4444;
            --warn: #F59E0B;
        }}
        html, body, [class*="css"] {{
            font-family: 'Inter', system-ui, 'Segoe UI', Arial, sans-serif;
            color: var(--text);
            font-size: 14px;
        }}
        .stApp {{
            background-color: var(--bg);
            background-image:
                radial-gradient(circle at 12% 8%, {accent}1F 0%, transparent 38%),
                radial-gradient(circle at 88% 14%, {secondary}1A 0%, transparent 40%),
                radial-gradient(circle at 50% 92%, #1E293B33 0%, transparent 50%);
            background-attachment: fixed;
        }}
        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, #090E1D 0%, #0D1428 100%) !important;
            border-right: 1px solid var(--border);
        }}
        h1, h2, h3, h4 {{
            font-family: 'Poppins', system-ui, sans-serif;
            color: var(--text);
            letter-spacing: -0.01em;
        }}
        h1 {{ font-size: 28px !important; font-weight: 700 !important; }}
        h2 {{ font-size: 20px !important; font-weight: 600 !important; }}
        h3 {{ font-size: 17px !important; font-weight: 600 !important; }}
        .c360-card {{
            background: var(--card);
            backdrop-filter: blur(8px);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 18px;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.30);
            transition: background 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
        }}
        .c360-card:hover {{
            background: var(--card-hover);
            border-color: {accent}88;
        }}
        .c360-kpi-value {{
            font-family: 'Inter', system-ui, sans-serif;
            font-size: 28px;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            color: var(--text);
            line-height: 1.2;
            margin: 6px 0 4px 0;
        }}
        .c360-kpi-label {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--muted);
            font-weight: 600;
        }}
        .c360-accent {{ color: var(--accent); }}
        .c360-badge {{
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            font-weight: 500;
            padding: 2px 9px;
            border-radius: 999px;
            border: 1px solid var(--border);
            display: inline-block;
            white-space: nowrap;
        }}
        .c360-header-bar {{
            background: linear-gradient(135deg, rgba(18, 26, 47, 0.95) 0%, rgba(22, 33, 62, 0.92) 100%);
            border: 1px solid var(--border);
            border-left: 4px solid var(--accent);
            border-radius: 12px;
            padding: 15px 20px;
            margin-bottom: 16px;
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 12px;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.32);
        }}
        .c360-footer {{
            margin-top: 28px;
            padding: 14px 18px;
            border-top: 1px solid var(--border);
            color: var(--muted);
            font-size: 12px;
        }}
        .c360-about {{
            background: linear-gradient(135deg, rgba(18, 26, 47, 0.90) 0%, rgba(15, 23, 42, 0.92) 100%);
            border: 1px solid var(--border);
            border-left: 3px solid var(--accent);
            border-radius: 10px;
            padding: 12px 16px;
            margin-bottom: 16px;
            font-size: 13.5px;
            line-height: 1.55;
            color: #E2E8F0;
        }}
        .c360-chart-explain {{
            background: rgba(15, 23, 42, 0.92);
            border: 1px solid var(--border);
            border-left: 3px solid var(--accent);
            border-radius: 8px;
            padding: 9px 13px;
            margin-top: -6px;
            margin-bottom: 10px;
            font-size: 12.5px;
            color: #CBD5E1;
            line-height: 1.45;
        }}
        div[data-testid="stMetric"] {{
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px 14px;
        }}
        div[data-testid="stMetricValue"] {{
            font-variant-numeric: tabular-nums;
            font-family: 'Inter', sans-serif;
            font-weight: 700;
        }}
        div[data-baseweb="select"] > div {{
            background-color: #11192E !important;
            border-color: var(--border) !important;
            border-radius: 8px !important;
        }}
        div.stButton > button[kind="primary"], div.stDownloadButton > button {{
            background: var(--accent) !important;
            color: var(--btn-text) !important;
            border: none !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button {{
            justify-content: flex-start !important;
            text-align: left !important;
            font-size: 13px !important;
            padding: 6px 10px !important;
            border-radius: 8px !important;
            border: 1px solid var(--border) !important;
            background: #11192E;
            color: #E8ECF5;
        }}
        section[data-testid="stSidebar"] div.stButton > button:hover {{
            background: #1A2440 !important;
            border-color: var(--accent) !important;
        }}
        section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
            background: var(--accent) !important;
            color: var(--btn-text) !important;
            border: 1px solid var(--accent) !important;
        }}
        div[data-baseweb="tab-list"] button[aria-selected="true"] {{
            color: var(--accent) !important;
            border-bottom-color: var(--accent) !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    return t


def style_plotly_fig(
    fig: go.Figure,
    company: Optional[str] = None,
    title: Optional[str] = None,
    industry: Optional[str] = None,
) -> go.Figure:
    """Apply Commerce360 dark analyst Plotly template."""
    t = get_theme(company=company, industry=industry)
    fig.update_layout(
        paper_bgcolor="rgba(11, 16, 32, 0.90)",
        plot_bgcolor="rgba(18, 26, 47, 0.90)",
        font=dict(family="Inter, system-ui, sans-serif", color="#E8ECF5", size=12),
        colorway=[t["accent"]] + COMPETITOR_PALETTE + ["#4F8CFF", "#22C55E", "#F59E0B"],
        title=dict(text=title, font=dict(family="Poppins, sans-serif", size=15, color="#F1F5F9"))
        if title
        else fig.layout.title,
        margin=dict(l=36, r=20, t=48 if title else 24, b=36),
        legend=dict(bgcolor="rgba(17,25,46,0.85)", bordercolor="#26314F", borderwidth=1),
        xaxis=dict(gridcolor="#26314F", zerolinecolor="#26314F"),
        yaxis=dict(gridcolor="#26314F", zerolinecolor="#26314F"),
    )
    return fig
