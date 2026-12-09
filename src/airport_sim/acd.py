"""Activity Cycle Diagram as Graphviz DOT (FR-11..FR-14).

Convention: rectangles = queues (passive states), circles/ellipses = activities (timed events).
"""
from __future__ import annotations

from .config import TerminalConfig

ACTIVITIES = ["Arrive", "Check-in", "Screening", "Board"]


def _lognormal_mean(mu: float, sigma: float) -> float:
    import math
    return math.exp(mu + sigma ** 2 / 2)


def activity_info(cfg: TerminalConfig) -> dict[str, dict[str, str]]:
    """Start condition, duration and end action for every activity (FR-14)."""
    ci_mean = _lognormal_mean(cfg.checkin_mu, cfg.checkin_sigma)
    sec_mean = _lognormal_mean(cfg.security_mu, cfg.security_sigma)
    return {
        "Arrive": {
            "start": "Scheduled flight departure minus passenger lead time (arrival process)",
            "duration": f"Lead time ~ Beta({cfg.lead_a}, {cfg.lead_b}) on [{cfg.lead_low:g}, {cfg.lead_high:g}] min; "
                        f"international flights +{cfg.intl_shift_min:g} min earlier",
            "end": f"{cfg.counter_share:.0%} of passengers join the check-in queue; the rest (kiosk/online) go straight to the security queue",
        },
        "Check-in": {
            "start": "Check-in queue >= 1 passenger AND counter idle >= 1 counter",
            "duration": f"Lognormal(mu={cfg.checkin_mu}, sigma={cfg.checkin_sigma}) min, mean {ci_mean:.2f} min",
            "end": f"Release 1 counter to 'Counter idle'; passenger walks {cfg.walk1} min (triangular) to the security queue",
        },
        "Screening": {
            "start": "Security queue >= 1 passenger AND lane idle >= 1 lane (open lanes only)",
            "duration": f"Lognormal(mu={cfg.security_mu}, sigma={cfg.security_sigma}) min, mean {sec_mean:.2f} min",
            "end": f"Release 1 lane to 'Lane idle'; passenger walks {cfg.walk2} min (triangular) to the gate area",
        },
        "Board": {
            "start": "Passenger reaches the gate area",
            "duration": "Instantaneous (no gate resource modelled in this version)",
            "end": f"Passenger leaves the system; counted as missed if later than {cfg.boarding_close_min:g} min before departure",
        },
    }


def build_acd_dot(cfg: TerminalConfig, highlight: str | None = None) -> str:
    def act(name: str) -> str:
        sel = name == highlight
        fill = "#1E3A8A" if sel else "#DCE1FF"
        font = "white" if sel else "#05297A"
        return f'"{name}" [shape=circle, style=filled, fillcolor="{fill}", fontcolor="{font}", color="#1E3A8A", width=0.95, fixedsize=true];'

    lines = [
        "digraph ACD {",
        '  rankdir=LR; bgcolor="transparent"; nodesep=0.5; ranksep=0.55;',
        '  node [fontname="Inter, Helvetica, Arial", fontsize=11];',
        '  edge [fontname="Inter, Helvetica, Arial", fontsize=9, color="#475569"];',
        '  node [shape=box, style="rounded,filled", fillcolor="#F1F5F9", color="#64748B", fontcolor="#0F172A"];',
        '  "Outside"; "Check-in queue"; "Security queue"; "Gate area";',
        f'  "Counter idle" [label="Counter idle\\nn = {cfg.checkin_counters}", fillcolor="#CCFBF1", color="#0EA5A4"];',
        f'  "Lane idle" [label="Lane idle\\nn = {cfg.security_lanes}' + (f' (+{cfg.standby_lanes} standby)' if cfg.dynamic.enabled else '') + '", fillcolor="#CCFBF1", color="#0EA5A4"];',
        *[f"  {act(a)}" for a in ACTIVITIES],
        '  "Outside" -> "Arrive" -> "Check-in queue" -> "Check-in" -> "Security queue" -> "Screening" -> "Gate area" -> "Board";',
        '  "Arrive" -> "Security queue" [style=dashed, label="kiosk / online"];',
        '  "Board" -> "Outside" [style=dotted, label="next passenger", constraint=false];',
        '  "Counter idle" -> "Check-in" [color="#0EA5A4", label="acquire"];',
        '  "Check-in" -> "Counter idle" [color="#0EA5A4", style=dashed, label="release", constraint=false];',
        '  "Lane idle" -> "Screening" [color="#0EA5A4", label="acquire"];',
        '  "Screening" -> "Lane idle" [color="#0EA5A4", style=dashed, label="release", constraint=false];',
        "}",
    ]
    return "\n".join(lines)
