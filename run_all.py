#!/usr/bin/env python
"""One command that rebuilds every table and figure (FR-49).

    python run_all.py              # full run: 30 replications per scenario (about 10-15 min on one core)
    python run_all.py --quick      # 5 replications, for development (about 2 min)
    python run_all.py --workers 4  # parallel replications
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true", help="use quick_replications from config/baseline.yaml")
    ap.add_argument("--workers", type=int, default=1, help="processes for parallel replications")
    ap.add_argument("--skip-grid", action="store_true", help="skip staffing grid and recommendation")
    ap.add_argument("--regenerate-data", action="store_true", help="overwrite the synthetic starter data")
    args = ap.parse_args()

    from make_synthetic_data import main as make_data
    from airport_sim.experiments import load_all_cached
    from airport_sim.pipeline import run_pipeline
    from airport_sim.report_figures import make_figures

    t0 = time.perf_counter()
    make_data(force=args.regenerate_data)
    info = run_pipeline(quick=args.quick, workers=args.workers, skip_grid=args.skip_grid,
                        progress=lambda m: print(f"[{time.perf_counter() - t0:6.0f}s] {m}", flush=True))
    paths = make_figures(load_all_cached(), info if "candidates" in info else None)
    print(f"[{time.perf_counter() - t0:6.0f}s] wrote {len(paths)} figures to results/figures and tables to results/tables")
    print("Start the dashboard with:  streamlit run app/streamlit_app.py")


if __name__ == "__main__":
    main()
