"""Shared state, data access and the page top bar used by every dashboard page."""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
for p in (ROOT / "src", ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from airport_sim.config import (CACHE_DIR, TerminalConfig, load_raw_config, load_scenarios, min_to_hhmm,  # noqa: E402
                                scenario_configs)
from airport_sim.pipeline import load_baseline_inputs, load_pipeline_info  # noqa: E402
from airport_sim.runner import ScenarioResult, config_fingerprint, load_result, run_replications  # noqa: E402

import theme  # noqa: E402

RUN_HINT = "python run_all.py --quick   (about 3 min)   or   python run_all.py   (full 30 replications)"


# -- API-compat helpers -------------------------------------------------------------------------------
def show_plot(fig, key: str | None = None) -> None:
    st.plotly_chart(fig, width="stretch", key=key, config={"displaylogo": False})


def show_df(df, height: int | None = None, **kw) -> None:
    if height is not None:
        kw["height"] = height
    st.dataframe(df, width="stretch", hide_index=True, **kw)


def terminal_profile() -> dict:
    """Product chrome for the demo terminal (YAML only — does not affect simulation fingerprints)."""
    raw = load_raw_config()
    profile = raw.get("terminal") or {}
    cfg = base_config()
    return {
        "name": profile.get("name", "Harbor International — Terminal 1"),
        "short_name": profile.get("short_name", "Harbor T1"),
        "scope": profile.get("scope", "Outbound"),
        "dataset": profile.get("dataset", "Seeded demo"),
        "window": f"{min_to_hhmm(cfg.start_min)}-{min_to_hhmm(cfg.end_min)}",
    }


# -- inputs ---------------------------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading configuration and flight schedule...")
def _base_inputs() -> tuple[TerminalConfig, pd.DataFrame]:
    raw = ROOT / (load_raw_config()["run"]["schedule_file"])
    if not raw.exists():
        from make_synthetic_data import main as make_data
        make_data()
    return load_baseline_inputs()


def base_config() -> TerminalConfig:
    return _base_inputs()[0]


def current_schedule() -> pd.DataFrame:
    return st.session_state.get("schedule_override", _base_inputs()[1])


def schedule_name() -> str:
    return st.session_state.get("schedule_name", Path(base_config().schedule_file).name)


def scenario_defs() -> dict[str, tuple[str, TerminalConfig]]:
    defs = scenario_configs(base_config(), load_scenarios())
    custom = st.session_state.get("custom_cfg")
    if custom is not None:
        defs["custom"] = ("Custom run", custom)
    return defs


def scenario_labels() -> dict[str, str]:
    return {k: v[0] for k, v in scenario_defs().items()}


# -- results ------------------------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def _disk_result(key: str, mtime: float) -> ScenarioResult | None:
    return load_result(key)


def disk_result(key: str) -> ScenarioResult | None:
    path = CACHE_DIR / f"scenario_{key}.pkl"
    return _disk_result(key, path.stat().st_mtime if path.exists() else 0.0)


def get_result(key: str) -> ScenarioResult | None:
    live = st.session_state.get("live", {}).get(key)
    return live if live is not None else disk_result(key)


def is_stale(res: ScenarioResult) -> bool:
    """True when the inputs (config or schedule) changed after these results were computed."""
    defs = scenario_defs()
    if res.key not in defs:
        return False
    return config_fingerprint(defs[res.key][1], current_schedule()) != res.fingerprint


def pipeline_info() -> dict | None:
    path = CACHE_DIR / "pipeline_info.pkl"
    return _info(path.stat().st_mtime if path.exists() else 0.0)


@st.cache_resource(show_spinner=False)
def _info(mtime: float):
    return load_pipeline_info()


def store_live(res: ScenarioResult) -> None:
    st.session_state.setdefault("live", {})[res.key] = res


def require_result(key: str) -> ScenarioResult:
    res = get_result(key)
    if res is None:
        theme.callout(f"No results for this scenario yet. Click 'Run simulation' above, or generate all results once with:  {RUN_HINT}",
                      "warning")
        st.stop()
    return res


# -- running simulations from the UI -------------------------------------------------------------------
def run_with_progress(cfg: TerminalConfig, key: str, label: str, n_reps: int) -> ScenarioResult:
    bar = st.progress(0.0, text=f"Running {label}: replication 0 of {n_reps}")

    def on_rep(i: int, n: int, _r) -> None:
        bar.progress(i / n, text=f"Running {label}: replication {i} of {n}")

    res = run_replications(cfg, current_schedule(), n_reps, key=key, label=label, on_rep=on_rep)
    bar.empty()
    store_live(res)
    return res


# -- top bar ------------------------------------------------------------------------------------------
def top_bar(title: str, subtitle: str | None = None) -> str:
    """Page title, scenario selector and 'Run simulation' button. Returns the selected scenario key."""
    cfg = base_config()
    profile = terminal_profile()
    if subtitle is None:
        subtitle = f"{profile['short_name']} · {profile['scope']}"
    labels = scenario_labels()
    if "pending_select" in st.session_state:
        st.session_state["scenario_key"] = st.session_state.pop("pending_select")
    if st.session_state.get("scenario_key") not in labels:
        st.session_state["scenario_key"] = "baseline"

    c1, c2, c3 = st.columns([5, 4, 2], vertical_alignment="bottom")
    with c1:
        theme.page_header(
            title,
            f"{subtitle} · {profile['window']} · schedule: {schedule_name()}",
        )
    with c2:
        key = st.selectbox("Scenario", list(labels), format_func=lambda k: f"{labels[k]}  ({scenario_defs()[k][1].describe()})",
                           key="scenario_key")
    with c3:
        clicked = st.button("Run simulation", type="primary", icon=":material/play_arrow:", width="stretch", key=f"run_top_{title}")
    if clicked:
        quick = st.session_state.get("quick_mode", False)
        n = cfg.quick_replications if quick else cfg.replications
        run_with_progress(scenario_defs()[key][1], key, labels[key], n)
    st.write("")
    return key


def stale_notice(res: ScenarioResult) -> None:
    if is_stale(res):
        theme.callout("These results were computed with a different configuration or flight schedule. Click 'Run simulation' or re-run run_all.py to refresh them.", "warning")
    if res.n_reps < 30:
        theme.callout(
            f"Quick run (n = {res.n_reps}). Use 30 replications for publication-grade confidence intervals.",
            "info",
        )


def sidebar_footer() -> None:
    cfg = base_config()
    profile = terminal_profile()
    with st.sidebar:
        st.toggle("Dark mode", key="dark_mode", help="Switch the dashboard between light and dark themes.")
        st.query_params["theme"] = "dark" if st.session_state["dark_mode"] else "light"
        st.markdown(
            f'<div class="side-chip"><small>Terminal</small><b>{theme.esc(profile["short_name"])}</b></div>'
            f'<div class="side-chip"><small>Operating window</small><b>{profile["window"]}</b></div>'
            f'<div class="side-chip"><small>Replications</small><b>n = {cfg.replications}</b></div>'
            f'<div class="side-chip"><small>Dataset</small><b>{theme.esc(profile["dataset"])}</b></div>',
            unsafe_allow_html=True)
