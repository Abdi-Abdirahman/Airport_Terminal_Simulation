"""Headless smoke tests: every dashboard page must render without exceptions (needs results from run_all.py)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from airport_sim.config import CACHE_DIR

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["overview", "data_inputs", "model_diagram", "run_simulation", "validation", "scenario_comparison", "recommendation", "help_about"]


@pytest.mark.skipif(not (CACHE_DIR / "scenario_baseline.pkl").exists(), reason="run `python run_all.py --quick` first")
@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page):
    at = AppTest.from_file(str(ROOT / "app" / "views" / f"{page}.py"), default_timeout=120).run()
    assert not at.exception, [e.value for e in at.exception]
