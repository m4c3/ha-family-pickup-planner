"""Reproducible local planner benchmark; no HA instance or personal data."""
import argparse
import asyncio
import json
import platform
import statistics
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_calendar_adapter import local, m as adapter, FakeBackend
from test_settings import FakeStore, fixture, m as models
from test_planner import p

BASE = date(2026, 1, 5)
CALENDAR = "local_pickup:c"


def stats(samples):
    ordered = sorted(samples)
    return {
        "median_ms": round(statistics.median(ordered) / 1e6, 6),
        "p95_ms": round(ordered[(95 * len(ordered) + 99) // 100 - 1] / 1e6, 6),
        "max_ms": round(max(ordered) / 1e6, 6),
    }


async def benchmark(size, repetitions):
    store = FakeStore()
    external = FakeBackend()
    backend = local.LocalBackend(store, external)
    await backend.load()
    rows = {}
    for i in range(size):
        day = BASE + timedelta(days=(i // 5) * 7 + i % 5)
        payload = adapter.pickup_payload("c", day, "Parent", "15:00", timezone.utc, "p")
        rows[str(i)] = backend.encode(str(i), payload)
    start_ns = perf_counter_ns()
    await backend.save({CALENDAR: rows})
    build_ms = (perf_counter_ns() - start_ns) / 1e6
    settings = models.validate(fixture())
    settings["holiday_calendar"] = None
    planner = p.Planner(None, local.LocalPickupCalendar(backend, timezone.utc))
    samples = {key: [] for key in ("linear_day", "indexed_day", "planner_day", "planner_week")}
    weeks = max(1, size // 5)
    for i in range(repetitions + 5):
        day = BASE + timedelta(weeks=(i * 37) % weeks)
        start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
        end = start + timedelta(days=1)
        t = perf_counter_ns()
        linear = [e for e in backend._events[CALENDAR] if local.overlaps_day(e, start, end)]
        linear_ns = perf_counter_ns() - t
        t = perf_counter_ns()
        indexed = backend.local_events(CALENDAR, start, end)
        indexed_ns = perf_counter_ns() - t
        assert indexed == linear, "Index differs from linear reference"
        t = perf_counter_ns()
        daily = await planner.day(settings, day)
        daily_ns = perf_counter_ns() - t
        t = perf_counter_ns()
        weekly = await planner.week(settings, day)
        weekly_ns = perf_counter_ns() - t
        assert daily == weekly[0]
        assert daily["children"][0]["status"] == "pickup"
        if i >= 5:
            for key, value in zip(samples, (linear_ns, indexed_ns, daily_ns, weekly_ns)):
                samples[key].append(value)
    assert not external.reads, "Unexpected external calendar access"
    return {
        "records": size,
        "samples": repetitions,
        "initial_save_and_index_ms": round(build_ms, 3),
        "median_index_speedup": round(statistics.median(samples["linear_day"]) /
                                      max(1, statistics.median(samples["indexed_day"])), 2),
        **{key: stats(values) for key, values in samples.items()},
    }


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[500, 5000, 20000])
    parser.add_argument("--repetitions", type=int, default=100)
    args = parser.parse_args()
    if args.repetitions < 1 or any(size < 5 or size > 100000 for size in args.sizes):
        parser.error("Use positive repetitions and sizes from 5 to 100000")
    results = [await benchmark(size, args.repetitions) for size in args.sizes]
    print(json.dumps({"python": platform.python_version(), "platform": platform.platform(),
                      "results": results}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
