"""Creates fake incidents in a fake online bookstore.

Every incident has a hidden cause. The agent never sees it. We only use it
afterwards, to check whether the agent was right.
"""

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

CAUSES = ("bad_deploy", "db_pool_exhausted", "memory_leak")

WINDOW_MINUTES = 60
MAX_DB_CONNECTIONS = 20
START_TIME = datetime(2026, 1, 15, 9, 0)


@dataclass
class Incident:
    seed: int
    alert: str
    logs: list[dict]
    metrics: dict[str, list[float]]
    cause: str  # The correct answer. Must never be shown to the agent.


def clock(minute: int) -> str:
    """Turn a minute number (0-59) into a readable time, like 09:42."""
    return (START_TIME + timedelta(minutes=minute)).strftime("%H:%M")


def create_incident(seed: int, cause: str | None = None) -> Incident:
    """Create one incident. The same seed always gives the same incident."""
    rng = random.Random(seed)
    cause = cause or rng.choice(CAUSES)
    if cause not in CAUSES:
        raise ValueError(f"Unknown cause: {cause}")

    start = rng.randint(30, 42)  # The minute when the problem begins
    metrics = _normal_metrics(rng)
    logs = _normal_logs(rng)

    if cause == "bad_deploy":
        _add_bad_deploy(rng, start, logs, metrics)
    elif cause == "db_pool_exhausted":
        _add_db_pool_exhausted(rng, start, logs, metrics)
    else:
        _add_memory_leak(rng, start, logs, metrics)

    # A harmless deploy earlier the same hour. It makes "blame the last deploy"
    # a trap, just like in real operations.
    if cause != "bad_deploy" and rng.random() < 0.5:
        _log(logs, rng.randint(3, 20), "INFO", f"Deploy finished: version 2.{rng.randint(1, 9)}.0")

    logs.sort(key=lambda entry: entry["time"])
    alert = (
        f"bookstore-api: customers are reporting errors and failed orders. "
        f"The problem started around {clock(start)}."
    )
    return Incident(seed, alert, logs, metrics, cause)


def _log(logs: list[dict], minute: int, level: str, message: str) -> None:
    logs.append({"time": clock(minute), "level": level, "message": message})


def _normal_metrics(rng: random.Random) -> dict[str, list[float]]:
    minutes = range(WINDOW_MINUTES)
    return {
        "error_rate_percent": [round(rng.uniform(0.1, 0.8), 1) for _ in minutes],
        "latency_ms": [float(rng.randint(90, 140)) for _ in minutes],
        "db_connections": [float(rng.randint(4, 9)) for _ in minutes],
        "memory_percent": [float(rng.randint(38, 46)) for _ in minutes],
    }


def _normal_logs(rng: random.Random) -> list[dict]:
    logs: list[dict] = []
    for minute in range(0, WINDOW_MINUTES, 3):
        _log(logs, minute, "INFO", f"GET /books/{rng.randint(100, 999)} returned 200")
    # Small warnings that happen all the time and mean nothing.
    _log(logs, rng.randint(0, 59), "WARN", "Slow query on table books (420 ms)")
    _log(logs, rng.randint(0, 59), "WARN", "Database connection reset, retry succeeded")
    return logs


def _add_bad_deploy(rng, start, logs, metrics) -> None:
    _log(logs, start - 1, "INFO", f"Deploy finished: version 3.{rng.randint(1, 9)}.0")
    for minute in range(start, WINDOW_MINUTES):
        metrics["error_rate_percent"][minute] = round(rng.uniform(22, 38), 1)
        if minute % 2 == 0:
            _log(logs, minute, "ERROR", "POST /orders returned 500: KeyError 'discount_code' in checkout.py")


def _add_db_pool_exhausted(rng, start, logs, metrics) -> None:
    for minute in range(start - 6, WINDOW_MINUTES):
        climbing = 10 + (minute - start + 6) * 2
        metrics["db_connections"][minute] = float(min(MAX_DB_CONNECTIONS, climbing))
    for minute in range(start, WINDOW_MINUTES):
        metrics["latency_ms"][minute] = float(rng.randint(4200, 5000))
        metrics["error_rate_percent"][minute] = round(rng.uniform(15, 30), 1)
        if minute % 2 == 0:
            _log(logs, minute, "ERROR", "POST /orders returned 503: timed out after 5000 ms waiting for a free connection")


def _add_memory_leak(rng, start, logs, metrics) -> None:
    for minute in range(start + 1):
        metrics["memory_percent"][minute] = round(40 + 58 * minute / start, 1)
    # After each crash the service restarts, and memory fills up again.
    crash = start
    while crash < WINDOW_MINUTES:
        _log(logs, crash, "ERROR", "Process exited with code 137")
        _log(logs, crash, "INFO", "Service started")
        next_crash = crash + rng.randint(8, 11)
        for minute in range(crash + 1, min(next_crash + 1, WINDOW_MINUTES)):
            metrics["memory_percent"][minute] = round(45 + 53 * (minute - crash) / (next_crash - crash), 1)
        for minute in range(crash, min(crash + 2, WINDOW_MINUTES)):
            metrics["error_rate_percent"][minute] = round(rng.uniform(40, 70), 1)
        crash = next_crash
