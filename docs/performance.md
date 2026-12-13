# Performance benchmark

Run from the repository root with Python 3.13 (no running Home Assistant required):

```sh
python tools/benchmark_planner.py --sizes 500 5000 20000 --repetitions 100
```

The benchmark uses synthetic weekday pickup records for one child, five warmup iterations per dataset, and deterministic query dates spread across the history. It measures median, p95 and maximum duration for linear and indexed day reads and full planner day/week requests. Initial in-memory save and index creation are reported separately. Indexed results must equal the linear reference; daily results must equal the corresponding weekly row. External calendar access is forbidden in this fixture.

CI retains JSON results as the `planner-benchmark` artifact. Compare results on comparable hardware and Python versions; no wall-clock threshold is enforced. The fake storage does not measure disk persistence, real HA WebSocket latency, Waze, calendar provider latency or browser rendering. These require separate live measurements; see [acceptance test plan](test-plan.md).

## Browser benchmark

Run from the repository root with Node.js 22:

```sh
npm install --no-save --ignore-scripts playwright@1.52.0
npx playwright install --with-deps chromium
node tools/benchmark_browser.cjs
```

The production card runs in headless Chromium at desktop (1440×950) and mobile (390×844) viewport sizes with the synthetic read-only demo. Each measurement has three warmups and 20 samples. Initial loading includes page navigation and availability rendering; week changes and unchanged background refreshes include two animation frames. The benchmark asserts that week dates change correctly and that unchanged refreshes preserve the existing DOM without calling render. Results are saved as the separate browser-benchmark CI artifact. Measurements include browser scheduling overhead and are not real HA WebSocket or mobile-device timings. No wall-clock failure thresholds are imposed.
