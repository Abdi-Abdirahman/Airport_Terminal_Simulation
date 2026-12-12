"""Visual design system: colors, CSS, KPI cards, chips, and Plotly styling."""
from __future__ import annotations

import html

import plotly.graph_objects as go
import streamlit as st

PRIMARY, TEAL, AMBER, RED, GREEN = "#1E3A8A", "#0EA5A4", "#F59E0B", "#DC2626", "#16A34A"
SLATE, GRID = "#475569", "#E2E8F0"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500&display=swap');
html, body, [class*="css"], .stApp, [data-testid="stMarkdownContainer"] { font-family: 'Inter', sans-serif; }
.stApp { background: #F8FAFC; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px; }
header[data-testid="stHeader"] { background: transparent; }
/* sidebar */
[data-testid="stSidebar"] { background: #0F172A; }
[data-testid="stSidebar"] * { color: #F8FAFC; }
[data-testid="stSidebar"] a, [data-testid="stSidebarNavLink"] { border-radius: 8px; transition: background 120ms ease-out; }
[data-testid="stSidebar"] a:hover, [data-testid="stSidebarNavLink"]:hover { background: #1E293B; }
[data-testid="stSidebarNavLink"][aria-current="page"], [data-testid="stSidebar"] a[aria-current="page"] { background: #1E293B; box-shadow: inset 3px 0 0 #0EA5A4; }
[data-testid="stSidebar"] .side-chip { background:#1E293B; border-radius:8px; padding:8px 12px; margin:6px 0; }
[data-testid="stSidebar"] .side-chip small { color:#94A3B8; display:block; font-size:11px; letter-spacing:.3px; text-transform:uppercase; }
[data-testid="stSidebar"] .side-chip b { font-size:14px; font-variant-numeric: tabular-nums; }
/* cards (st.container(key="card_...")) */
[class*="st-key-card_"] { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:20px 24px;
  box-shadow: 0 1px 3px rgba(15,23,42,.06), 0 4px 12px rgba(15,23,42,.04);
  transition: box-shadow 150ms ease-out, border-color 150ms ease-out; }
[class*="st-key-card_"]:hover { border-color:#CBD5E1; box-shadow: 0 2px 6px rgba(15,23,42,.08), 0 8px 20px rgba(15,23,42,.05); }
.card-title { font-size:16px; font-weight:600; color:#0F172A; margin:0 0 2px 0; }
.card-sub { font-size:13px; color:#475569; margin:0 0 8px 0; }
h1.ph { font-size:24px; font-weight:700; letter-spacing:-.4px; margin:0; color:#0F172A; padding:0; }
p.ph-sub { font-size:13px; color:#475569; margin:2px 0 0 0; }
/* KPI tile */
.kpi { background:#fff; border:1px solid #E2E8F0; border-radius:12px; padding:18px 20px; height:100%;
  box-shadow: 0 1px 3px rgba(15,23,42,.06), 0 4px 12px rgba(15,23,42,.04);
  transition: transform 150ms ease-out, box-shadow 150ms ease-out, border-color 150ms ease-out; }
.kpi:hover { transform: translateY(-2px); border-color:#CBD5E1; box-shadow: 0 4px 10px rgba(15,23,42,.08), 0 10px 24px rgba(15,23,42,.06); }
.kpi .lbl { font-size:12px; font-weight:500; color:#475569; letter-spacing:.1px; }
.kpi .val { font-size:30px; font-weight:700; color:#0F172A; letter-spacing:-.5px; font-variant-numeric: tabular-nums; line-height:1.15; margin-top:4px; }
.kpi .val span.u { font-size:14px; font-weight:500; color:#475569; margin-left:4px; }
.kpi .ci { font-size:12px; color:#475569; font-variant-numeric: tabular-nums; margin-top:2px; min-height:16px; }
.kpi .sub { font-size:12px; color:#64748B; margin-top:6px; }
.kpi .delta { font-size:11.5px; font-weight:600; margin-top:4px; font-variant-numeric: tabular-nums; }
.kpi .delta-good { color:#16A34A; } .kpi .delta-bad { color:#DC2626; } .kpi .delta-flat { color:#64748B; }
/* SLA banner */
.sla-strip { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;
  background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:12px 18px; margin-bottom:14px;
  box-shadow: 0 1px 3px rgba(15,23,42,.05); }
.sla-strip .sla-left { display:flex; align-items:center; gap:10px; font-size:13.5px; color:#0F172A; font-weight:500; }
.sla-strip .sla-pills { display:flex; flex-wrap:wrap; gap:8px; }
.sla-pill { display:inline-flex; align-items:center; gap:6px; padding:4px 11px; border-radius:9999px; font-size:12px; font-weight:600; font-variant-numeric: tabular-nums; }
.sla-ok { background:#DCFCE7; color:#002109; } .sla-fail { background:#FEE2E2; color:#93000B; } .sla-warn { background:#FEF3C7; color:#472A00; }
.chip { display:inline-block; padding:2px 10px; border-radius:9999px; font-size:11px; font-weight:600; letter-spacing:.3px; margin-top:8px; }
.chip-success { background:#DCFCE7; color:#002109; } .chip-warning { background:#FEF3C7; color:#472A00; }
.chip-danger { background:#FEE2E2; color:#93000B; } .chip-info { background:#DCE1FF; color:#05297A; }
.chip-neutral { background:#E2E8F0; color:#0F172A; }
.badge { display:inline-block; padding:1px 9px; border-radius:9999px; font-size:11px; font-weight:600; }
.callout { border-radius:12px; padding:12px 16px; font-size:13.5px; margin:8px 0; border:1px solid; }
.callout-info { background:#DCE1FF; border-color:#c3ccff; color:#05297A; }
.callout-warning { background:#FEF3C7; border-color:#fde68a; color:#472A00; }
.callout-danger { background:#FEE2E2; border-color:#fecaca; color:#93000B; }
.callout-success { background:#DCFCE7; border-color:#bbf7d0; color:#002109; }
.bar-row { margin: 10px 0 14px 0; } .bar-row .top { display:flex; justify-content:space-between; font-size:13.5px; font-weight:500; }
.bar-row .track { background:#E2E8F0; border-radius:9999px; height:10px; margin-top:6px; overflow:hidden; }
.bar-row .fill { height:10px; border-radius:9999px; } .bar-row .cap { font-size:12px; color:#475569; margin-top:4px; }
.hero { background: linear-gradient(135deg,#1E3A8A,#274bb0); color:#fff; border-radius:12px; padding:22px 26px; }
.hero small { color:#c7d2fe; letter-spacing:.4px; text-transform:uppercase; font-weight:600; font-size:11px; }
.hero h2 { color:#fff; font-size:26px; margin:6px 0; letter-spacing:-.4px; } .hero p { color:#e0e7ff; margin:0; font-size:14px; }
.mono { font-family:'JetBrains Mono', monospace; font-size:12px; }
.stButton > button[kind="primary"] { background:#1E3A8A; border:0; border-radius:8px; font-weight:600; }
.stButton > button, .stDownloadButton > button { border-radius:8px; }
[data-testid="stTabs"] button[role="tab"] { font-weight:500; }
.brand-rail { padding: 4px 0 10px 0; border-bottom: 1px solid #1E293B; margin-bottom: 8px; }
.brand-rail .product { font-size: 15px; font-weight: 700; letter-spacing: -.2px; color: #F8FAFC; }
.brand-rail .tag { font-size: 11px; color: #94A3B8; margin-top: 2px; }
.insight { background:#FFFFFF; border:1px solid #E2E8F0; border-left:4px solid #0EA5A4; border-radius:10px;
  padding:12px 16px; font-size:13.5px; color:#0F172A; margin:8px 0 14px 0;
  box-shadow: 0 1px 3px rgba(15,23,42,.06); }
.insight strong { color:#0F172A; }
"""


def inject_css() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def esc(text: object) -> str:
    return html.escape(str(text))


def page_header(title: str, subtitle: str = "") -> None:
    sub = f'<p class="ph-sub">{esc(subtitle)}</p>' if subtitle else ""
    st.markdown(f'<h1 class="ph">{esc(title)}</h1>{sub}', unsafe_allow_html=True)


def card(key: str, title: str | None = None, subtitle: str | None = None):
    """A white elevated card. Use as `with card("overview_wait", "Title", "subtitle"):`."""
    box = st.container(key=f"card_{key}")
    if title:
        box.markdown(f'<div class="card-title">{esc(title)}</div>' + (f'<div class="card-sub">{esc(subtitle)}</div>' if subtitle else ""),
                     unsafe_allow_html=True)
    return box


def chip(text: str, kind: str = "neutral") -> str:
    return f'<span class="chip chip-{kind}">{esc(text)}</span>'


def badge(text: str, color: str) -> str:
    tint = {
        "Measured": ("#DCFCE7", "#002109"),
        "Fitted": ("#DCE1FF", "#05297A"),
        "From paper": ("#CCFBF1", "#00504F"),
        "Assumed": ("#FEF3C7", "#472A00"),
        "Policy": ("#E0E7FF", "#312E81"),
        "Baseline": ("#E0F2FE", "#0C4A6E"),
        "Seeded demo": ("#E0F2FE", "#0C4A6E"),
        "Synthetic": ("#E0F2FE", "#0C4A6E"),
    }.get(text, ("#E2E8F0", "#0F172A"))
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


def style_fig(fig: go.Figure, height: int = 340, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", size=12, color="#0F172A"), hovermode="x unified", showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID)
    return fig


def hour_labels(start_h: int, n: int) -> list[str]:
    return [f"{(start_h + i) % 24:02d}:00" for i in range(n)]
