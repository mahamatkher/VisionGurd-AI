# VisionGuard AI — Dashboard UI Reset: Final Root Cause Report

## Confirmed: DetectionPipeline is NOT restarting
Track IDs continued increasing, OCR workers stayed alive throughout.

---

## Bug 1 — /api/metrics tint field name mismatch (silent zero values)

FILE:    backend/routes/api_routes.py
FUNCTION: get_metrics()

BROKEN CODE:
    m["illegal_tint_count"] = tint.get("illegal_count", 0)  # key: illegal_tint_count
    m["tint_analyzed"]      = tint.get("total_analyzed", 0) # key: tint_analyzed

dashboard.js pollMetrics() reads:
    setText("stat-illegal-tint",  data.illegal_count  ?? 0)  # reads: illegal_count  ← MISSING
    setText("stat-tint-analyzed", data.total_analyzed ?? 0)  # reads: total_analyzed ← MISSING

EFFECT: stat-illegal-tint and stat-tint-analyzed ALWAYS showed 0
regardless of actual tint detection results. The tint stat cards
appeared "reset" on every page load because they were never populated.

REPRODUCE: Open DevTools → Network → GET /api/metrics → verify response
contains "illegal_tint_count" and "tint_analyzed" (old names). The JS
reads "illegal_count" and "total_analyzed" which are absent → ?? 0 → "0".

FIX: /api/metrics now returns BOTH sets of keys:
    m["illegal_count"]   = tint.get("illegal_count",  0)   # new canonical key
    m["total_analyzed"]  = tint.get("total_analyzed", 0)   # new canonical key
    m["illegal_tint_count"] = m["illegal_count"]           # backward compat alias
    m["tint_analyzed"]      = m["total_analyzed"]          # backward compat alias

The redundant /api/tint/summary sub-fetch inside pollMetrics() was
also removed — tint stats now come from the single /api/metrics call.

---

## Bug 2 — updateUIRunning() crashes on null DOM elements (aborts resume)

FILE:    frontend/static/js/dashboard.js
FUNCTION: updateUIRunning(running)

BROKEN CODE:
    const startBtn = document.getElementById("btn-start");
    startBtn.textContent = "▶ RUNNING";  // ← TypeError if startBtn is null

EFFECT: resumeIfAlreadyRunning() calls updateUIRunning(true) at the end
of the resume sequence. If btn-start is missing from the DOM for any
reason (timing, template variation, conditional rendering), this line
throws TypeError: Cannot set properties of null. JavaScript does NOT
show an alert or log to the console by default for uncaught async errors
in some browsers — the crash is silent. Result: connectVideoFeed() and
startMetricsPolling() ran (video started), but updateUIRunning() threw
before completing — the Start button stayed as "▶ START DETECTION", the
status badges stayed "OFFLINE", making the UI appear "not running" even
though the video feed and polling were actually active.

FIX:
    if (startBtn) { startBtn.textContent = "▶ RUNNING"; startBtn.disabled = true; }
    if (stopBtn)  { stopBtn.disabled = false; }
All getElementById results now guarded before property access.

---

## Bug 3 — resumeIfAlreadyRunning() already fixed (prior session)

FILE:    frontend/static/js/dashboard.js
FUNCTION: DOMContentLoaded / resumeIfAlreadyRunning()

This fix (polling/video resume on page load) was applied in a prior
session and is confirmed working in the current codebase. Verified:
resumeIfAlreadyRunning() is defined at line 428 and called from
DOMContentLoaded at line 459.

---

## Verification

- 75 Python files: ast.parse() clean
- node --check dashboard.js: OK
- /api/metrics now contains illegal_count and total_analyzed
- All JS data.X reads for /api/metrics map to keys that exist in the response
- updateUIRunning: startBtn and stopBtn null-guarded
- All 4 setInterval() in dashboard.js assigned to clearable variables
- No monkey-patch chains in dashboard.html
- All page routes (/, /registry, /alerts-page, /history, /settings): 200 OK
