# VisionGuard AI — Navigation "Reset" Root Cause + Fix

## ROOT CAUSE (confirmed, single fix)

**The DetectionPipeline was NEVER restarting.** The illusion of a reset
was caused entirely by `frontend/static/js/dashboard.js`'s
`DOMContentLoaded` handler never checking server-side pipeline state.

### The gap
- `connectVideoFeed()`, `startMetricsPolling()` (drives `pollMetrics`),
  `startTintStatusPolling()`, `startSysMonitor()`, and
  `updateUIRunning(true)` were ONLY called from inside
  `startDetection()`'s success branch — a one-shot action tied to
  clicking `#btn-start`.
- `let isRunning = false` and `chartData = {labels:[],...}` are
  plain JS variables — they re-initialize to empty/false on EVERY
  full page load (server-rendered Jinja — navigating to
  Registry/Alerts/History and back means `dashboard.js` re-executes
  from scratch).
- `<img id="live-feed" src="">` — empty `src`, so the browser makes no
  request to `/video_feed` until JS sets it.
- `DOMContentLoaded` called only `initChart()`, `loadDetections()`,
  `syncSystemStatus()` — none of which check `/detection_status` or
  resume video/polling.

### Result
Returning to Dashboard while `pipeline.is_running === true` produced:
blank video element, stat cards stuck at HTML-default `0`, empty trend
chart, START button still reading "▶ START DETECTION" — visually
identical to "everything restarted," with **zero** actual engine restart.

---

## FIX

**File:** `frontend/static/js/dashboard.js`

Added `resumeIfAlreadyRunning()`, called first inside
`DOMContentLoaded`:

```js
async function resumeIfAlreadyRunning() {
    const res  = await fetch("/detection_status");
    const data = await res.json();
    if (data.is_running) {
        isRunning = true;
        connectVideoFeed();
        startMetricsPolling();
        if (typeof startTintStatusPolling === 'function') startTintStatusPolling();
        if (typeof startSysMonitor === 'function') startSysMonitor();
        updateUIRunning(true);
    }
}
```

This makes Dashboard a pure VIEWER: on every load it asks the server
"are you already running?" and if so, resumes exactly as if Start had
just been clicked — same code path (`connectVideoFeed`,
`startMetricsPolling`, `updateUIRunning`), zero duplication, zero new
backend endpoints (`/detection_status` already existed and already
returns `is_running`).

---

## Residual cosmetic effect (NOT fixed — explicitly out of scope)

The trend chart (`chartData`) is a client-side-only rolling buffer with
no backend history. After the fix, it will still render empty on page
load and rebuild over ~30 seconds of polling — counters/video/status
are correct immediately, but the chart's visual history is lost on
navigation. Per "STOP ADDING FEATURES," no new backend ring-buffer/
persistence was added for this — documenting as a known limitation.

---

## Verification performed
- 75 Python files: `ast.parse()` clean.
- `node --check dashboard.js`: syntax OK.
- `GET /detection_status` returns `{is_running, model_ready, vehicle_count}`
  — confirmed this is the exact field `resumeIfAlreadyRunning()` checks.
- Brace/paren/bracket balance and declaration-order checks on the
  modified file.
