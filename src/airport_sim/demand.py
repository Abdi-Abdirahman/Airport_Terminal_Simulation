"""Passenger generation: flights -> passengers with arrival times and pre-drawn random times.

Every random quantity is pre-drawn per passenger from its own seeded stream, so two scenarios run with the
same seed see exactly the same passengers (common random numbers, FR-25 / FR-37).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import TerminalConfig
from .schedule import departure_minutes


@dataclass
class PassengerBatch:
    n: int
    arrival: np.ndarray        # minutes since midnight, sorted ascending
    departure: np.ndarray      # scheduled departure of the passenger's flight
    flight_idx: np.ndarray
    uses_counter: np.ndarray   # bool
    svc_checkin: np.ndarray    # minutes
    svc_security: np.ndarray
    walk1: np.ndarray
    walk2: np.ndarray
    lead: np.ndarray


def build_passengers(cfg: TerminalConfig, schedule: pd.DataFrame, seed: int) -> PassengerBatch:
    streams = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(5)]
    r_arr, r_ci, r_sec, r_walk, r_mode = streams

    seats = schedule["aircraft_seats"].to_numpy(float)
    load = schedule["load_factor"].to_numpy(float)
    dep = departure_minutes(schedule)
    intl = (schedule["route_type"].to_numpy() == "International")
    per_flight = np.round(seats * load * cfg.demand_multiplier).astype(int)
    n = int(per_flight.sum())

    flight_idx = np.repeat(np.arange(len(schedule)), per_flight)
    lead = cfg.lead_low + (cfg.lead_high - cfg.lead_low) * r_arr.beta(cfg.lead_a, cfg.lead_b, n)
    lead = lead + np.where(intl[flight_idx], cfg.intl_shift_min, 0.0)
    departure = dep[flight_idx]
    arrival = departure - lead
    # Passengers who would arrive before the terminal opens are spread over the time that remains
    # (instead of piling up at the opening minute, which would create an artificial spike).
    u = r_arr.random(n)
    early = arrival < cfg.start_min
    room = np.maximum(departure - cfg.lead_low - cfg.start_min, 1.0)
    arrival = np.where(early, cfg.start_min + u * room, arrival)
    lead = departure - arrival

    uses_counter = r_mode.random(n) < cfg.counter_share
    svc_ci = r_ci.lognormal(cfg.checkin_mu, cfg.checkin_sigma, n)
    svc_sec = r_sec.lognormal(cfg.security_mu, cfg.security_sigma, n)
    w1 = r_walk.triangular(*cfg.walk1, n)
    w2 = r_walk.triangular(*cfg.walk2, n)

    order = np.argsort(arrival, kind="stable")
    return PassengerBatch(
        n=n, arrival=arrival[order], departure=departure[order], flight_idx=flight_idx[order],
        uses_counter=uses_counter[order], svc_checkin=svc_ci[order], svc_security=svc_sec[order],
        walk1=w1[order], walk2=w2[order], lead=lead[order],
    )
