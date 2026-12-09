"""SimPy model of the outbound terminal (ACD: arrive -> check-in -> security -> gate).

ACD mapping (Choi & Kang, ch. 6)
    queues (passive states):  check-in queue, security queue, counter idle, lane idle, gate area
    activities (timed):       arrive, check-in, walk, screening, walk to gate, board
A `Stage` is a pool of identical servers (counters or lanes) with either one shared FIFO queue or one queue
per server (shortest-queue join). It keeps time-weighted areas so utilization and queue lengths are exact.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import simpy

from .config import TerminalConfig
from .demand import PassengerBatch, build_passengers

SAMPLE_MIN = 5  # minutes between queue-length samples


class Stage:
    """A group of servers with shared or per-server queues, dynamic open/close and exact time-averages."""

    def __init__(self, env: simpy.Environment, name: str, n_base: int, n_max: int, layout: str):
        if layout not in ("shared", "multiple"):
            raise ValueError("layout must be 'shared' or 'multiple'")
        self.env, self.name, self.layout = env, name, layout
        self.n_base, self.n_max = n_base, max(n_max, n_base)
        self.open = [i < n_base for i in range(self.n_max)]
        self.busy = [False] * self.n_max
        self.q = [deque() for _ in range(self.n_max)]   # per-server queues ("multiple" layout)
        self.shared: deque = deque()                     # shared queue ("shared" layout)
        self.act = [self.open[i] for i in range(self.n_max)]
        self.open_list = [i for i in range(self.n_max) if self.open[i]]
        self.nwait = self.nbusy = 0
        self.nactive = n_base
        self.nactive_extra = 0
        self.last = env.now
        self.a_q = self.a_busy = self.a_active = self.a_extra = 0.0
        self.peak_wait = 0
        self.max_busy = 0
        self.max_open = n_base

    # -- bookkeeping ------------------------------------------------------------------------------------
    def accumulate(self) -> None:
        dt = self.env.now - self.last
        if dt > 0:
            self.a_q += self.nwait * dt
            self.a_busy += self.nbusy * dt
            self.a_active += self.nactive * dt
            self.a_extra += self.nactive_extra * dt
            self.last = self.env.now

    def _is_active(self, i: int) -> bool:
        return self.open[i] or self.busy[i] or (self.layout == "multiple" and bool(self.q[i]))

    def _refresh(self, i: int) -> None:
        now_active = self._is_active(i)
        if now_active != self.act[i]:
            step = 1 if now_active else -1
            self.nactive += step
            if i >= self.n_base:
                self.nactive_extra += step
            self.act[i] = now_active

    def _start(self, i: int, ev: simpy.Event) -> None:
        self.busy[i] = True
        self.nbusy += 1
        self.max_busy = max(self.max_busy, self.nbusy)
        self._refresh(i)
        ev.succeed(i)

    @property
    def nopen(self) -> int:
        return len(self.open_list)

    @property
    def queue_len(self) -> int:
        return self.nwait

    # -- passenger-facing API ---------------------------------------------------------------------------
    def acquire(self) -> simpy.Event:
        """Return an event that fires (with the server index) when service may start."""
        self.accumulate()
        ev = self.env.event()
        if self.layout == "shared":
            idle = next((i for i in self.open_list if not self.busy[i]), None)
            if idle is not None:
                self._start(idle, ev)
            else:
                self.shared.append(ev)
                self.nwait += 1
        else:
            i = min(self.open_list, key=lambda k: (self.busy[k] + len(self.q[k]), k))
            if not self.busy[i]:
                self._start(i, ev)
            else:
                self.q[i].append(ev)
                self.nwait += 1
                self._refresh(i)
        self.peak_wait = max(self.peak_wait, self.nwait)
        return ev

    def release(self, i: int) -> None:
        self.accumulate()
        self.busy[i] = False
        self.nbusy -= 1
        if self.layout == "shared":
            if self.open[i] and self.shared:
                self.nwait -= 1
                self._start(i, self.shared.popleft())
        elif self.q[i]:
            self.nwait -= 1
            self._start(i, self.q[i].popleft())
        self._refresh(i)

    # -- capacity changes (dynamic lanes) ---------------------------------------------------------------
    def open_server(self, i: int) -> None:
        self.accumulate()
        self.open[i] = True
        self.open_list = [k for k in range(self.n_max) if self.open[k]]
        self.max_open = max(self.max_open, self.nopen)
        if self.layout == "shared" and self.shared and not self.busy[i]:
            self.nwait -= 1
            self._start(i, self.shared.popleft())
        self._refresh(i)

    def close_server(self, i: int) -> None:
        self.accumulate()
        self.open[i] = False
        self.open_list = [k for k in range(self.n_max) if self.open[k]]
        self._refresh(i)


@dataclass
class RepResult:
    seed: int
    kpis: dict[str, float]
    hourly_checkin: np.ndarray      # mean wait by hour of arrival, minutes (NaN when no data)
    hourly_security: np.ndarray
    queue_t: np.ndarray             # minutes since midnight of each sample
    queue_checkin: np.ndarray
    queue_security: np.ndarray
    open_lanes: np.ndarray
    arrivals15: np.ndarray          # passenger arrivals per 15 min
    flight_dep15: np.ndarray        # departures per 15 min
    lane_open_events: list[float] = field(default_factory=list)


def _controller(env: simpy.Environment, sec: Stage, cfg: TerminalConfig, events: list[float]):
    """Dynamic lane opening: open a standby lane after a mobilization lag, close it when the queue is short."""
    d = cfg.dynamic
    reserved: set[int] = set()

    def opener(i: int):
        yield env.timeout(d.mobilization_lag_min)
        reserved.discard(i)
        sec.open_server(i)
        events.append(env.now)

    while True:
        yield env.timeout(d.check_interval_min)
        q = sec.queue_len
        if q > d.open_above and sec.nopen + len(reserved) < sec.n_max:
            i = next(k for k in range(sec.n_base, sec.n_max) if not sec.open[k] and k not in reserved)
            reserved.add(i)
            env.process(opener(i))
        elif q < d.close_below and not reserved and sec.nopen > sec.n_base:
            sec.close_server(max(sec.open_list))


def simulate(cfg: TerminalConfig, schedule: pd.DataFrame, seed: int) -> RepResult:
    """Run one replication of the operating day and return aggregated results."""
    B: PassengerBatch = build_passengers(cfg, schedule, seed)
    env = simpy.Environment(initial_time=cfg.start_min)
    ci = Stage(env, "checkin", cfg.checkin_counters, cfg.checkin_counters, cfg.queue_layout)
    sec = Stage(env, "security", cfg.security_lanes, cfg.max_security_lanes, cfg.queue_layout)
    n = B.n
    wait_ci = np.full(n, np.nan)
    wait_sec = np.zeros(n)
    t_sec_arrival = np.zeros(n)
    t_gate = np.zeros(n)
    finished = 0
    done = env.event()

    arrival, uses = B.arrival.tolist(), B.uses_counter.tolist()
    s_ci, s_sec = B.svc_checkin.tolist(), B.svc_security.tolist()
    w1, w2 = B.walk1.tolist(), B.walk2.tolist()

    def passenger(k: int):
        nonlocal finished
        if uses[k]:
            t0 = env.now
            i = yield ci.acquire()
            wait_ci[k] = env.now - t0
            yield env.timeout(s_ci[k])
            ci.release(i)
            yield env.timeout(w1[k])
        t_sec_arrival[k] = env.now
        j = yield sec.acquire()
        wait_sec[k] = env.now - t_sec_arrival[k]
        yield env.timeout(s_sec[k])
        sec.release(j)
        yield env.timeout(w2[k])
        t_gate[k] = env.now
        finished += 1
        if finished == n and not done.triggered:
            done.succeed()

    def arrivals():
        for k in range(n):
            dt = arrival[k] - env.now
            if dt > 0:
                yield env.timeout(dt)
            env.process(passenger(k))

    n_samples = int(cfg.window_hours * 60 / SAMPLE_MIN)
    q_t = cfg.start_min + SAMPLE_MIN * np.arange(n_samples)
    q_ci, q_sec, q_open = np.zeros(n_samples), np.zeros(n_samples), np.zeros(n_samples)

    def monitor():
        for s in range(n_samples):
            q_ci[s], q_sec[s], q_open[s] = ci.queue_len, sec.queue_len, sec.nopen
            yield env.timeout(SAMPLE_MIN)

    open_events: list[float] = []
    if n > 0:
        env.process(arrivals())
        env.process(monitor())
        if cfg.dynamic.enabled and sec.n_max > sec.n_base:
            env.process(_controller(env, sec, cfg, open_events))
        env.run(until=done)
    ci.accumulate()
    sec.accumulate()
    span = max(env.now - cfg.start_min, 1e-9)

    return RepResult(
        seed=seed,
        kpis=_kpis(cfg, B, ci, sec, wait_ci, wait_sec, t_gate, span),
        hourly_checkin=_hourly(cfg, B.arrival, wait_ci),
        hourly_security=_hourly(cfg, t_sec_arrival, wait_sec),
        queue_t=q_t, queue_checkin=q_ci, queue_security=q_sec, open_lanes=q_open,
        arrivals15=_hist15(cfg, B.arrival),
        flight_dep15=_hist15(cfg, np.unique(np.c_[B.flight_idx, B.departure], axis=0)[:, 1]),
        lane_open_events=open_events,
    )


def _hist15(cfg: TerminalConfig, times: np.ndarray) -> np.ndarray:
    bins = int(cfg.window_hours * 4)
    idx = np.clip(((times - cfg.start_min) // 15).astype(int), 0, bins - 1)
    return np.bincount(idx, minlength=bins).astype(float)


def _hourly(cfg: TerminalConfig, times: np.ndarray, waits: np.ndarray) -> np.ndarray:
    hours = int(cfg.window_hours)
    idx = np.clip(((times - cfg.start_min) // 60).astype(int), 0, hours - 1)
    ok = ~np.isnan(waits)
    sums = np.bincount(idx[ok], weights=waits[ok], minlength=hours)
    cnts = np.bincount(idx[ok], minlength=hours)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(cnts > 0, sums / cnts, np.nan)


def _kpis(cfg, B, ci, sec, wait_ci, wait_sec, t_gate, span) -> dict[str, float]:
    n = B.n
    if n == 0:
        return {k: 0.0 for k in ("pax",)}
    wc = wait_ci[~np.isnan(wait_ci)]
    total = np.nan_to_num(wait_ci) + wait_sec
    system = t_gate - B.arrival
    missed = int((t_gate > B.departure - cfg.boarding_close_min).sum())
    return {
        "pax": float(n),
        "checkin_wait_mean": float(wc.mean()) if wc.size else 0.0,
        "security_wait_mean": float(wait_sec.mean()),
        "total_wait_mean": float(total.mean()),
        "checkin_wait_p95": float(np.percentile(wc, 95)) if wc.size else 0.0,
        "security_wait_p95": float(np.percentile(wait_sec, 95)),
        "max_system_time": float(system.max()),
        "p95_system_time": float(np.percentile(system, 95)),
        "checkin_util": 100.0 * ci.a_busy / ci.a_active if ci.a_active else 0.0,
        "security_util": 100.0 * sec.a_busy / sec.a_active if sec.a_active else 0.0,
        "checkin_queue_avg": ci.a_q / span,
        "security_queue_avg": sec.a_q / span,
        "peak_checkin_queue": float(ci.peak_wait),
        "peak_security_queue": float(sec.peak_wait),
        "counter_hours": cfg.checkin_counters * cfg.window_hours,
        "lane_hours": cfg.security_lanes * cfg.window_hours + sec.a_extra / 60.0,
        "missed": float(missed),
    }
