---
name: "AirportSim — Terminal Simulation Analytics"
description: "Clean, high-trust light analytics dashboard with a dark-navy navigation rail, white elevated cards, deep blue primary actions, and semantic simulation status hues."
---

## Overview

AirportSim is a discrete-event simulation dashboard for modeling outbound airport terminal operations (check-in, security screening, and boarding) across a full 20-hour operating day. Designed for operations students and airport terminal managers, the interface prioritizes clarity, scannable KPIs, and unmistakable bottleneck visibility. It pairs a structured **Corporate / Modern** analytics aesthetic with crisp tabular numerals, generous card breathing room, and semantic status colors that immediately distinguish healthy throughput from queue congestion.

## Colors

The palette anchors on a deep authoritative blue (`#1E3A8A`) for primary actions and a dark-navy sidebar (`#0F172A`) that frames a bright, airy workspace (`#F8FAFC`) populated by crisp white cards (`#FFFFFF`). Teal (`#0EA5A4`), amber (`#F59E0B`), red (`#DC2626`), and green (`#16A34A`) are reserved strictly for simulation series and threshold states.

- **Primary (`#1E3A8A`):** Deep blue used for primary CTAs like "Run simulation", active scenario highlights, and primary chart series.
- **Accent Teal (`#0EA5A4`):** Secondary chart series (security lanes / throughput) and active focus indicators; paired with accessible `#006A69` for small text on light surfaces.
- **Status Colors:** Warning amber (`#F59E0B`), danger red (`#DC2626`), and success green (`#16A34A`) communicate SLA thresholds and utilization alerts, paired with high-contrast container tints for badges.
- **Dark-Navy Sidebar (`#0F172A`):** Persistent navigation rail grounding the dashboard with muted slate labels and bright white active states.

```yaml
colors:
  accent-teal: "#0EA5A4"
  warning-amber: "#F59E0B"
  danger-red: "#DC2626"
  success-green: "#16A34A"
  sidebar-navy: "#0F172A"
  on-sidebar-navy: "#F8FAFC"
  sidebar-navy-hover: "#1E293B"
  sidebar-navy-muted: "#94A3B8"
  light:
    primary: "#1E3A8A"
    on-primary: "#FFFFFF"
    primary-container: "#DCE1FF"
    on-primary-container: "#05297A"
    secondary: "#006A69"
    on-secondary: "#FFFFFF"
    secondary-container: "#CCFBF1"
    on-secondary-container: "#00504F"
    error: "#DC2626"
    on-error: "#FFFFFF"
    error-container: "#FEE2E2"
    on-error-container: "#93000B"
    warning: "#855300"
    on-warning: "#FFFFFF"
    warning-container: "#FEF3C7"
    on-warning-container: "#472A00"
    success: "#006E2D"
    on-success: "#FFFFFF"
    success-container: "#DCFCE7"
    on-success-container: "#002109"
    background: "#F8FAFC"
    on-background: "#0F172A"
    surface: "#F8FAFC"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F1F5F9"
    surface-container: "#E2E8F0"
    surface-container-high: "#CBD5E1"
    on-surface: "#0F172A"
    on-surface-variant: "#475569"
    outline: "#64748B"
    outline-variant: "#E2E8F0"
```

## Typography

**Inter** is used across all display, heading, body, and label roles for its crisp legibility at small data-table sizes and built-in `tabular-nums` support. **JetBrains Mono** is available for simulation seed IDs, timestamps, and numeric badges where fixed-width alignment aids scanning.

```yaml
typography:
  display-lg:
    fontFamily: "Inter"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Inter"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Inter"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: -0.4px
  headline-md:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.25px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: -0.1px
  body-md:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Inter"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-sm:
    fontFamily: "JetBrains Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

The desktop shell uses a **fixed 256px left dark-navy sidebar** paired with a **sticky 64px top bar** and a **12-column fluid main grid** (`24px` gutters, `24px–32px` page padding). Cards and charts align strictly to 12-column tracks (e.g., 3-col KPI tiles, 7/5 or 8/4 chart splits, 12-col full-width data sections). An 8px base spacing scale (with 4px half-steps) governs all internal card padding (`20px–24px`) and element gaps.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Cards sit on a cool `#F8FAFC` canvas using pure `#FFFFFF` fills, a subtle `1px solid #E2E8F0` hairline border, and soft ambient shadows (`0 1px 3px rgba(15, 23, 42, 0.06), 0 4px 12px rgba(15, 23, 42, 0.04)`). Interactive hover states gently lift the shadow without shifting layout. No heavy drop shadows or glassmorphism blurs are used.

## Shapes

All primary dashboard cards, chart containers, and panels use **12px (`rounded-md`)** corners as requested. Buttons, inputs, and scenario selectors use **8px (`rounded`)** corners, and status pills or replication badges use full pill rounding (`9999px`).

```yaml
rounded:
  sm: 4px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  full: 9999px
```

## Motion & Micro-interaction

Interactions are crisp and analytical—state transitions on sidebar items, scenario selectors, and buttons resolve in `120ms ease-out`. Chart bars and tooltips respond immediately without bouncy or decorative looping animations.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Analytical, clear, and practical—bridging academic discrete-event simulation terminology (replications, 95% CI, utilization, system time) with actionable airport operations language.
- **Capitalisation:** Sentence case for headings, card titles, table headers, and button labels ("Run simulation", "Average check-in wait").
- **Numbers & Units:** Always include explicit units (`min`, `%`, `pax/hr`, `counters`, `lanes`, `flights`) and 24-hour clock format (`04:00–24:00`). Use `tabular-nums` on all metrics and chart axes.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Select** → `@components/select.html` — `select-native`, `select-custom`
