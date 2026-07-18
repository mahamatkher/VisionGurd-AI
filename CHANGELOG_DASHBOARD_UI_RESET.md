# VisionGuard AI — Dashboard UI Reset Bug: Root Cause + Fixes

## Confirmed: DetectionPipeline was NOT restarting
Track IDs continued increasing, OCR workers stayed alive — confirmed.
The pipeline ran uninterrupted the whole time.

---

## Bug 1 (PRIMARY) — dashboard.js had no resume-on-load logic
FILE:    frontend/static/js/dashboard.js
FUNCTIONS: DOMContentLoaded handler (line ~401)

PROBLEM: connectVideoFeed(), startMetricsPolling(), startTintTablePolling(),
         startTintStatusPolling(), startSysMonitor(), and updateUIRunning(true)
         were ONLY called from inside startDetection()'s success branch — a
         one-shot action tied to clicking the START button.
         `let isRunning = false` re-initializes to false on every full page
         load (including navigating back to Dashboard via server-rendered Jinja).
         `<img id="live-feed" src="">` — empty src, no video until JS sets it.

RESULT:  Returning to Dashboard produced: blank video element, stat cards
         stuck at HTML-default "0", empty trend chart, START button still
         reading "▶ START DETECTION" — visually identical to "everything
         restarted" with zero actual engine restart.

FIX:     resumeIfAlreadyRunning() called from DOMContentLoaded. Fetches
         GET /detection_status; if is_running === true, calls connectVideoFeed()
         + startMetricsPolling() + all polling functions + updateUIRunning(true).

---

## Bug 2 — pollMetrics monkey-patched twice via closure chains
FILES:   frontend/static/js/dashboard.js (Phase-3 block) +
         frontend/templates/dashboard.html (inline script, line 731)

PROBLEM: Two separate wrappers each saved _originalPollMetrics and wrapped it.
         Every 1-second tick: inner wrapper called _origPollMetrics() → outer
         wrapper called _origPollMetrics() again → two /api/plates/summary +
         two /api/tint/summary requests per tick. Race condition: the slower
         response could arrive AFTER the faster one and overwrite stat card
         values with older data — visible as values "flickering back" to a
         previous count, which users interpret as a reset.

FIX:     pollMetrics defined ONCE in dashboard.js with all three fetches
         (/api/metrics, /api/plates/summary, /api/tint/summary) inline.
         dashboard.html monkey-patch removed entirely.

---

## Bug 3 — startDetection / stopDetection monkey-patched twice
FILES:   frontend/static/js/dashboard.js (Phase-3 tint block) +
         frontend/templates/dashboard.html (inline script, line 703/714)

PROBLEM: Two separate closure chains. Any throw in any wrapper silently
         prevented subsequent hooks (video manager, ALPR, YouTube,
         verification) from running. Partial start = some pollers running,
         others not = inconsistent UI state that looks like a partial reset.

FIX:     startDetection and stopDetection defined ONCE in dashboard.js with
         all integration hooks called explicitly. dashboard.html wrappers
         removed.

---

## Bug 4 — Naked setInterval accumulating on every page load
FILE:    frontend/templates/dashboard.html (line 751)

PROBLEM: setInterval(() => { /* update status-source */ }, 3000) — not
         assigned to a variable, therefore impossible to clear. Every
         navigation back to Dashboard registered an additional 3s interval
         for the same DOM element. After 5 round-trips: 5 competing
         intervals updating #status-source, each with their own closure
         over window.VM from a DIFFERENT page-load moment.

FIX:     Assigned to let _srcStatusInterval. DOMContentLoaded calls
         clearInterval(_srcStatusInterval) before re-registering.

---

## Bug 5 — loadDetections and syncSystemStatus intervals un-clearable
FILE:    frontend/static/js/dashboard.js (lines 452-453)

PROBLEM: setInterval(loadDetections, 10000) and setInterval(syncSystemStatus,
         15000) registered as naked calls — no variable reference, cannot be
         cleared. Accumulate on repeated navigation back to Dashboard (same
         as Bug 4, minor severity since these only do read operations).

FIX:     Assigned to detectionsInterval and syncStatusInterval.

---

## Verification
- node --check dashboard.js: OK
- 75 Python files ast.parse(): OK
- No monkey-patch chains in dashboard.html
- pollMetrics defined exactly once
- startDetection/stopDetection defined exactly once
- 0 naked setInterval() in dashboard.html
- All 4 setInterval() in dashboard.js assigned to variables
- resumeIfAlreadyRunning() present and called in DOMContentLoaded
