# Group 4 - task split (5 members) and status

The assignment lists 8 roles; with 5 people they are combined as below. Everyone commits to Git, writes part of the report and speaks in the presentation.
**Rule:** work on a branch, open a pull request, a teammate reviews, CI (`pytest`) must be green.

## Who does what

| Member | Roles | Owns (files) | Main deliverables |
|---|---|---|---|
| **A** | Project manager + report editor | `docs/`, `.github/`, `README.md`, report | GitHub board/issues, weekly meeting, contribution log, report assembly (15-20 pp), Group 6 contact + usefulness form (Week 8), peer-evaluation form |
| **B** | Data engineer + input modelling | `data/`, `scripts/`, `schedule.py`, `distributions.py`, `config/baseline.yaml` | Find real flight schedule, arrival curve and service times (or published parameters); licenses; `DATA_NOTES.md`; fit + goodness-of-fit; cross-check with Group 6 toolkit; keep the *provenance* table honest |
| **C** | Modeler + validator | `acd.py`, `validation.py`, `tests/test_verification.py`, `data/reference_kpis.csv`, `data/calibration_log.csv` | ACD in the report, assumptions list, verification plan, reference KPIs from the paper, **tolerance decided before looking at results**, calibration log, validation chapter |
| **D** | Programmer (simulation core) | `model.py`, `demand.py`, `runner.py`, `config.py` | Make the model match the reference airport (gates, immigration, flight-based counters...), performance (multiprocessing), more tests, code quality (type hints, docstrings, linter) |
| **E** | Statistics (output side) + dashboard + presenter | `stats.py`, `experiments.py`, `recommend.py`, `report_figures.py`, `pipeline.py`, `app/` | Experiments (30 reps), CIs, paired t-tests, replications check, regression/optimisation, 6+ plots, Streamlit dashboard, demo, presentation lead |

## What the starter already contains

| Area | Status |
|---|---|
| ACD model in SimPy, shared/multiple queues, dynamic lanes, seeds, CRN | done (D to extend) |
| Distribution fitting + GOF (KS, chi-square, AIC), Q-Q plots | done (B to feed real data) |
| 95% CI, paired t-test, replications calculator, Pareto recommendation | done (E) |
| Streamlit dashboard, 8 pages | done (E); needs real data and polish |
| Verification tests: M/M/1, M/M/c (Erlang C), hand calculation, invariants, reproducibility, CRN | done (C reviews) |
| Real data | **missing** - all data are synthetic |
| Validation against real KPIs | **missing** - `reference_kpis.csv` is empty on purpose |
| Regression / response-surface analysis (FR-41 gives *either* regression or optimisation) | optimisation (Pareto search) done; add regression if wanted |
| Boarding gates, immigration, flight-based counter assignment | not modelled (optional) |
| Report, slides, peer evaluation, contribution log | to do |

## Week plan (matches the 8-week timeline)

| Week | Milestone | A | B | C | D | E |
|---|---|---|---|---|---|---|
| 1 | Proposal: system, data source, model diagram | proposal, board | choose reference paper(s), data inventory | ACD draft, assumptions | repo/CI running | design screens (done), repo layout |
| 2 | Data cleaning + input modelling | track | real data in `data/raw`, fits, `params` | reference KPIs | support B | dashboard Data page with real files |
| 3-4 | Implementation + verification | review PRs | cross-check fits | verification plan, tests | adapt model to the reference airport | scenarios in `scenarios.yaml` |
| 5 | Calibration + validation | validation chapter text | recheck inputs | **validation table**, calibration log | fix model gaps | Validation page with real values |
| 6-7 | Experiments + output analysis | report chapters | - | - | speed-up | `run_all.py` (30 reps), plots, recommendation |
| 8 | Report, presentation, demo | final report, forms | proofread data chapter | proofread model chapter | clean-up, tag release | slides, 2-min demo (quick mode) |

## Interfaces between members (do not break these)
- `config/baseline.yaml` + `config/scenarios.yaml` are the only way to change parameters.
- `simulate(cfg, schedule, seed) -> RepResult` (D) is what experiments (E) and tests (C) call.
- KPI keys are defined once in `src/airport_sim/kpis.py`; the validation CSV (C) and dashboard (E) use these keys.
- Data files (B) keep their column names; the dashboard reads them directly.

## Definition of done for every task
Tests pass (`pytest`), `python run_all.py --quick` still works, the dashboard page still renders, and the change is documented (README or report text).

## Starter issue list (copy into GitHub Issues)
1. [B] Pick reference paper; record its KPIs, resource counts and flight schedule shape in `DATA_NOTES.md`
2. [B] Replace synthetic service times and lead times with real/published data; update provenance table
3. [C] Fill `data/reference_kpis.csv`; write the validation tolerance (and why) in the report *before* validating
4. [D] Resize `baseline.yaml` to the reference airport (counters, lanes, flights) and re-check utilization
5. [D] Decide whether gates/immigration are needed; extend `model.py` + ACD accordingly
6. [E] Run `python run_all.py` (30 reps), check replications sufficiency (`required_replications`)
7. [E] Add regression/response-surface analysis on counters x lanes (optional if optimisation is kept)
8. [C] Hand-trace a 5-passenger run against the ACD for the report (FR-28)
9. [A] Report skeleton with the 9 required items; contribution log template
10. [A] Group 6 toolkit: file at least one concrete issue/example; submit usefulness form in Week 8
