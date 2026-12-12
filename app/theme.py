"""Visual design system: colors, CSS, KPI cards, chips and Plotly styling."""
from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

PRIMARY, TEAL, AMBER, RED, GREEN = "#1E3A8A", "#0EA5A4", "#F59E0B", "#DC2626", "#16A34A"
SLATE, GRID = "#475569", "#E2E8F0"

PALETTES = {
    "light": {
        "color_scheme": "light",
        "background": "#F8FAFC",
        "text": "#0F172A",
        "muted": "#475569",
        "subtle": "#64748B",
        "surface": "#FFFFFF",
        "border": "#E2E8F0",
        "grid": "#E2E8F0",
        "sidebar": "#F1F5F9",
        "sidebar_text": "#0F172A",
        "sidebar_muted": "#64748B",
        "sidebar_hover": "#E2E8F0",
        "sidebar_card": "#FFFFFF",
        "primary": "#1E3A8A",
        "success_bg": "#DCFCE7",
        "success_text": "#14532D",
        "success_border": "#BBF7D0",
        "warning_bg": "#FEF3C7",
        "warning_text": "#713F12",
        "warning_border": "#FDE68A",
        "danger_bg": "#FEE2E2",
        "danger_text": "#7F1D1D",
        "danger_border": "#FECACA",
        "info_bg": "#DCE1FF",
        "info_text": "#05297A",
        "info_border": "#C3CCFF",
        "neutral_bg": "#E2E8F0",
        "neutral_text": "#0F172A",
    },
    "dark": {
        "color_scheme": "dark",
        "background": "#0B1120",
        "text": "#E2E8F0",
        "muted": "#CBD5E1",
        "subtle": "#94A3B8",
        "surface": "#151F32",
        "border": "#334155",
        "grid": "#334155",
        "sidebar": "#0F172A",
        "sidebar_text": "#F8FAFC",
        "sidebar_muted": "#94A3B8",
        "sidebar_hover": "#1E293B",
        "sidebar_card": "#1E293B",
        "primary": "#3B82F6",
        "success_bg": "#123A2A",
        "success_text": "#BBF7D0",
        "success_border": "#166534",
        "warning_bg": "#422D0B",
        "warning_text": "#FDE68A",
        "warning_border": "#854D0E",
        "danger_bg": "#451A1A",
        "danger_text": "#FECACA",
        "danger_border": "#991B1B",
        "info_bg": "#172554",
        "info_text": "#BFDBFE",
        "info_border": "#1D4ED8",
        "neutral_bg": "#334155",
        "neutral_text": "#E2E8F0",
    },
}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap');
:root {
  color-scheme: {{color_scheme}};
  --app-bg: {{background}};
  --app-text: {{text}};
  --app-muted: {{muted}};
  --app-subtle: {{subtle}};
  --app-surface: {{surface}};
  --app-border: {{border}};
  --app-grid: {{grid}};
  --app-sidebar: {{sidebar}};
  --app-sidebar-text: {{sidebar_text}};
  --app-sidebar-muted: {{sidebar_muted}};
  --app-sidebar-hover: {{sidebar_hover}};
  --app-sidebar-card: {{sidebar_card}};
  --app-primary: {{primary}};
  --app-success-bg: {{success_bg}};
  --app-success-text: {{success_text}};
  --app-success-border: {{success_border}};
  --app-warning-bg: {{warning_bg}};
  --app-warning-text: {{warning_text}};
  --app-warning-border: {{warning_border}};
  --app-danger-bg: {{danger_bg}};
  --app-danger-text: {{danger_text}};
  --app-danger-border: {{danger_border}};
  --app-info-bg: {{info_bg}};
  --app-info-text: {{info_text}};
  --app-info-border: {{info_border}};
  --app-neutral-bg: {{neutral_bg}};
  --app-neutral-text: {{neutral_text}};
}
html, body, [class*="css"], .stApp, [data-testid="stMarkdownContainer"] { font-family: 'Inter', sans-serif; }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background:var(--app-bg); color:var(--app-text); }
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, [data-testid="stCaptionContainer"] { color:var(--app-text); }
.block-container { padding-top:1.6rem; padding-bottom:3rem; max-width:1400px; }
header[data-testid="stHeader"] { background:var(--app-bg); }
/* Sidebar and navigation */
[data-testid="stSidebar"] { background:var(--app-sidebar); color:var(--app-sidebar-text); }
[data-testid="stSidebar"] * { color:var(--app-sidebar-text); }
[data-testid="stSidebar"] a, [data-testid="stSidebarNavLink"] { border-radius:8px; transition:background 120ms ease-out; }
[data-testid="stSidebar"] a:hover, [data-testid="stSidebarNavLink"]:hover { background:var(--app-sidebar-hover); }
[data-testid="stSidebarNavLink"][aria-current="page"], [data-testid="stSidebar"] a[aria-current="page"] {
  background:var(--app-sidebar-hover); box-shadow:inset 3px 0 0 #0EA5A4;
}
[data-testid="stSidebar"] .side-chip { background:var(--app-sidebar-card); border-radius:8px; padding:8px 12px; margin:6px 0; }
[data-testid="stSidebar"] .side-chip small { color:var(--app-sidebar-muted); display:block; font-size:11px; letter-spacing:.3px; text-transform:uppercase; }
[data-testid="stSidebar"] .side-chip b { font-size:14px; font-variant-numeric:tabular-nums; }
[data-testid="stSidebar"] [data-baseweb="select"] > div, [data-testid="stSidebar"] input { background:var(--app-sidebar-card); }
/* Cards */
[class*="st-key-card_"] { background:var(--app-surface); border:1px solid var(--app-border); border-radius:12px; padding:20px 24px;
  box-shadow:0 1px 3px rgba(15,23,42,.06), 0 4px 12px rgba(15,23,42,.04); }
.card-title { font-size:16px; font-weight:600; color:var(--app-text); margin:0 0 2px 0; }
.card-sub { font-size:13px; color:var(--app-muted); margin:0 0 8px 0; }
h1.ph { font-size:24px; font-weight:700; letter-spacing:-.4px; margin:0; color:var(--app-text); padding:0; }
p.ph-sub { font-size:13px; color:var(--app-muted); margin:2px 0 0 0; }
/* KPI tile */
.kpi { background:var(--app-surface); border:1px solid var(--app-border); border-radius:12px; padding:18px 20px; height:100%;
  box-shadow:0 1px 3px rgba(15,23,42,.06), 0 4px 12px rgba(15,23,42,.04); }
.kpi .lbl { font-size:12px; font-weight:500; color:var(--app-muted); letter-spacing:.1px; }
.kpi .val { font-size:30px; font-weight:700; color:var(--app-text); letter-spacing:-.5px; font-variant-numeric:tabular-nums; line-height:1.15; margin-top:4px; }
.kpi .val span.u { font-size:14px; font-weight:500; color:var(--app-muted); margin-left:4px; }
.kpi .ci { font-size:12px; color:var(--app-muted); font-variant-numeric:tabular-nums; margin-top:2px; min-height:16px; }
.kpi .sub { font-size:12px; color:var(--app-subtle); margin-top:6px; }
.chip { display:inline-block; padding:2px 10px; border-radius:9999px; font-size:11px; font-weight:600; letter-spacing:.3px; margin-top:8px; }
.chip-success { background:var(--app-success-bg); color:var(--app-success-text); }
.chip-warning { background:var(--app-warning-bg); color:var(--app-warning-text); }
.chip-danger { background:var(--app-danger-bg); color:var(--app-danger-text); }
.chip-info { background:var(--app-info-bg); color:var(--app-info-text); }
.chip-neutral { background:var(--app-neutral-bg); color:var(--app-neutral-text); }
.badge { display:inline-block; padding:1px 9px; border-radius:9999px; font-size:11px; font-weight:600; }
.callout { border-radius:12px; padding:12px 16px; font-size:13.5px; margin:8px 0; border:1px solid; }
.callout-info { background:var(--app-info-bg); border-color:var(--app-info-border); color:var(--app-info-text); }
.callout-warning { background:var(--app-warning-bg); border-color:var(--app-warning-border); color:var(--app-warning-text); }
.callout-danger { background:var(--app-danger-bg); border-color:var(--app-danger-border); color:var(--app-danger-text); }
.callout-success { background:var(--app-success-bg); border-color:var(--app-success-border); color:var(--app-success-text); }
.bar-row { margin:10px 0 14px 0; }
.bar-row .top { display:flex; justify-content:space-between; font-size:13.5px; font-weight:500; }
.bar-row .track { background:var(--app-border); border-radius:9999px; height:10px; margin-top:6px; overflow:hidden; }
.bar-row .fill { height:10px; border-radius:9999px; }
.bar-row .cap { font-size:12px; color:var(--app-muted); margin-top:4px; }
.hero { background:linear-gradient(135deg,#1E3A8A,#274bb0); color:#fff; border-radius:12px; padding:22px 26px; }
.hero small { color:#c7d2fe; letter-spacing:.4px; text-transform:uppercase; font-weight:600; font-size:11px; }
.hero h2 { color:#fff; font-size:26px; margin:6px 0; letter-spacing:-.4px; }
.hero p { color:#e0e7ff; margin:0; font-size:14px; }
.mono { font-family:'JetBrains Mono', monospace; font-size:12px; }
.stButton > button[kind="primary"] { background:var(--app-primary); border:0; border-radius:8px; font-weight:600; color:#fff; }
.stButton > button, .stDownloadButton > button { border-radius:8px; }
[data-testid="stMain"] [data-baseweb="select"] > div,
[data-testid="stMain"] input, [data-testid="stMain"] textarea {
  background:var(--app-surface); color:var(--app-text); border-color:var(--app-border);
}
[data-testid="stMain"] [data-testid="stDataFrame"], [data-testid="stMain"] [data-testid="stTable"] {
  background:var(--app-surface); color:var(--app-text); border-color:var(--app-border);
}
[data-testid="stTabs"] button[role="tab"] { font-weight:500; }
.brand-rail { padding:4px 0 10px 0; border-bottom:1px solid var(--app-border); margin-bottom:8px; }
.brand-rail .product { font-size:15px; font-weight:700; letter-spacing:-.2px; color:var(--app-sidebar-text); }
.brand-rail .tag { font-size:11px; color:var(--app-sidebar-muted); margin-top:2px; }
.insight { background:var(--app-surface); border:1px solid var(--app-border); border-left:4px solid #0EA5A4; border-radius:10px;
  padding:12px 16px; font-size:13.5px; color:var(--app-text); margin:8px 0 14px 0;
  box-shadow:0 1px 3px rgba(15,23,42,.06); }
.insight strong { color:var(--app-text); }
"""


def is_dark_mode() -> bool:
    """Return the session preference, initializing it from the shareable URL setting."""
    if "dark_mode" not in st.session_state:
        st.session_state["dark_mode"] = st.query_params.get("theme", "light") == "dark"
    return bool(st.session_state["dark_mode"])


def palette(dark: bool | None = None) -> dict[str, str]:
    if dark is None:
        dark = is_dark_mode()
    return PALETTES["dark" if dark else "light"]


def build_css(dark: bool = False) -> str:
    css = CSS
    for key, value in PALETTES["dark" if dark else "light"].items():
        css = css.replace("{{" + key + "}}", value)
    return css


def inject_css() -> None:
    st.markdown(f"<style>{build_css(is_dark_mode())}</style>", unsafe_allow_html=True)


def esc(text: object) -> str:
    return html.escape(str(text))


def page_header(title: str, subtitle: str = "") -> None:
    sub = f'<p class="ph-sub">{esc(subtitle)}</p>' if subtitle else ""
    st.markdown(f'<h1 class="ph">{esc(title)}</h1>{sub}', unsafe_allow_html=True)


def card(key: str, title: str | None = None, subtitle: str | None = None):
    """A themed elevated card. Use as `with card("overview_wait", "Title", "subtitle"):`."""
    box = st.container(key=f"card_{key}")
    if title:
        box.markdown(f'<div class="card-title">{esc(title)}</div>' + (f'<div class="card-sub">{esc(subtitle)}</div>' if subtitle else ""),
                     unsafe_allow_html=True)
    return box


def chip(text: str, kind: str = "neutral") -> str:
    return f'<span class="chip chip-{kind}">{esc(text)}</span>'


def badge(text: str, color: str) -> str:
    p = palette()
    tints = {
        "Measured": (p["success_bg"], p["success_text"]),
        "Fitted": (p["info_bg"], p["info_text"]),
        "From paper": (p["success_bg"], p["success_text"]),
        "Assumed": (p["warning_bg"], p["warning_text"]),
        "Policy": (p["info_bg"], p["info_text"]),
        "Seeded demo": (p["info_bg"], p["info_text"]),
        "Synthetic": (p["danger_bg"], p["danger_text"]),
    }
    tint = tints.get(text, (p["neutral_bg"], p["neutral_text"]))
    return f'<span class="badge" style="background:{tint[0]};color:{tint[1]}">{esc(text)}</span>'


def kpi_card(
    label: str,
    value: str,
    unit: str = "",
    ci: str = "",
    sub: str = "",
    chip_text: str = "",
    kind: str = "neutral",
    delta_text: str = "",
    delta_kind: str = "flat",
) -> str:
    delta_html = f'<div class="delta delta-{delta_kind}">{esc(delta_text)}</div>' if delta_text else ""
    return (f'<div class="kpi"><div class="lbl">{esc(label)}</div>'
            f'<div class="val">{esc(value)}<span class="u">{esc(unit)}</span></div>'
            f'<div class="ci">{esc(ci)}</div>{delta_html}<div class="sub">{esc(sub)}</div>'
            f'{chip(chip_text, kind) if chip_text else ""}</div>')


def sla_pill(label: str, ok: bool, detail: str) -> str:
    cls = "sla-ok" if ok else "sla-fail"
    mark = "✓" if ok else "✕"
    return f'<span class="sla-pill {cls}">{mark} {esc(label)}: {esc(detail)}</span>'


def callout(text: str, kind: str = "info") -> None:
    st.markdown(f'<div class="callout callout-{kind}">{esc(text)}</div>', unsafe_allow_html=True)


def insight(text: str) -> None:
    """Ops-style insight strip (bottlenecks, peak banks) — not a warning banner."""
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)


def progress_bar_row(label: str, pct: float, caption: str) -> str:
    color = RED if pct >= 90 else AMBER if pct >= 80 else PRIMARY
    return (f'<div class="bar-row"><div class="top"><span>{esc(label)}</span><span style="font-variant-numeric:tabular-nums">{pct:.0f}%</span></div>'
            f'<div class="track"><div class="fill" style="width:{min(pct, 100):.0f}%;background:{color}"></div></div>'
            f'<div class="cap">{esc(caption)}</div></div>')


def style_fig(fig: go.Figure, height: int = 340, legend: bool = True, dark: bool | None = None) -> go.Figure:
    p = palette(dark)
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12, color=p["text"]), hovermode="x unified", showlegend=legend,
        hoverlabel=dict(bgcolor=p["surface"], font=dict(color=p["text"])),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=p["text"])),
    )
    fig.update_xaxes(gridcolor=p["grid"], zeroline=False, linecolor=p["grid"], tickfont=dict(color=p["muted"]))
    fig.update_yaxes(gridcolor=p["grid"], zeroline=False, linecolor=p["grid"], tickfont=dict(color=p["muted"]))
    return fig


def hour_labels(start_h: int, n: int) -> list[str]:
    return [f"{(start_h + i) % 24:02d}:00" for i in range(n)]
