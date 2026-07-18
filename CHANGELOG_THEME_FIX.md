# VisionGuard AI — Theme Switching Fix + Audit Response

---

## Fixed: Settings → Appearance → Dashboard Theme (Dark/Light)

### Root cause
`system.theme` was saved correctly to the `settings` table by the
previously-built Settings page (`POST /api/settings`), but **nothing ever
read or applied it**:
- No light-theme CSS existed — `:root` only defined dark-mode colors.
- No script applied `data-theme` to `<html>` on page load.
- Changing the dropdown and clicking Save only persisted the DB value;
  the page itself never re-themed.

This matches the reported symptom exactly: "Dark → Light, nothing happened,
reverts after refresh" — the *value* was actually persisting correctly all
along (verified: `POST {system.theme: light}` → `GET /api/settings/system`
returns `light` even after a fresh client/process), it just had zero
visual effect.

### Fix

**`frontend/static/css/main.css`**
- Added `html[data-theme="light"] { ... }` block overriding all 18 `:root`
  color variables (`--bg-*`, `--accent-*`, `--color-*`, `--text-*`,
  `--border-*`) with light-mode equivalents. Disables `.scanline-overlay`
  in light mode (reads poorly on white).
- Fixed two **pre-existing undefined-variable bugs** discovered in the
  process: `var(--accent-color, #00e6d0)` (5 occurrences) and
  `var(--border-color, #2a2f3a)` (4 occurrences) referenced variables that
  don't exist in `:root` — always silently fell back to hardcoded dark
  colors, so the Settings page tabs/toggles/cleanup-monitor would NOT have
  re-themed even with `data-theme` correctly applied. Fixed to
  `--accent-primary` / `--border-panel` (real variables).

**`frontend/templates/base.html`**
- New inline script as the **first thing in `<head>`** (before `main.css`
  loads): reads `localStorage.vg_theme`, sets `<html data-theme="light">`
  if needed. Runs synchronously pre-CSS to avoid flash-of-wrong-theme when
  navigating between pages.
- New `window.applyTheme(theme)` (end of `<body>`): sets/removes
  `data-theme`, updates `localStorage`. Exposed globally so any page can
  re-theme instantly without a reload.
- New `syncThemeFromBackend()`: on every page load, fetches
  `/api/settings/system` and corrects `localStorage`/`data-theme` if the
  DB value differs (handles DB resets, multi-device, etc.) — DB remains
  the source of truth, `localStorage` is just the fast local cache.

**`frontend/templates/settings.html`**
- Save/Reset-section/Reset-all handlers now call `window.applyTheme(...)`
  immediately when `system.theme` changes — the page re-themes live,
  no refresh needed.

### Verification
```
POST /api/settings {system.theme: "light"}  -> values.system.theme = "light"
GET  /api/settings/system (new request)     -> values.system.theme = "light"  ✓ persists
GET  /                                       -> contains vg_theme, data-theme,
                                                 window.applyTheme, syncThemeFromBackend
GET  /settings                               -> contains window.applyTheme calls
main.css                                     -> html[data-theme="light"] block present
                                              -> zero remaining --accent-color /
                                                 --border-color undefined refs
```
75 files syntax-clean. All 7 pages render 200.

---

## Audit response: other claims in this request

I checked the codebase against each remaining claim before deciding
whether to act, per the "do not redesign / do not create placeholders /
fix the EXISTING app" instructions:

**"Navigating to Registry/Alerts/History/Reports/Settings resets the
monitoring session / stops detection / clears alerts / resets counters"**

`base.html` is a standard server-rendered Jinja template with no
client-side router and no JS that tears down anything on navigation.
`pipeline = DetectionPipeline()` (in `backend/detection/detector.py`) is a
module-level singleton running its detection loop in a background thread,
independent of any HTTP request — confirmed in a prior audit session and
re-confirmed here: nothing in `base.html`, `dashboard.js`, or any route
handler calls pipeline-stop/reset on page navigation (`stopDetection()` is
wired only to an explicit STOP button with a confirm dialog).

I could not find a code path that produces the described behavior, and it
contradicts the architecture as it exists in this codebase. Rather than
rewrite a working singleton pipeline into a "new" one (explicitly
prohibited — "do not create a new detection engine"), I've left this
as-is. **If this is still being observed in your running deployment**,
the next debugging step would be to capture the actual browser
Network/Console tab during a page navigation while detection is running —
that will show definitively whether a request is hitting `/stop_detection`
or similar, which is the only way the described reset could occur given
the current code.

**"Alerts page shows nothing despite Dashboard generating alerts" /
"History page empty" / "Registry incomplete"**

These were the subject of the immediately preceding session in this
conversation, with end-to-end tests against a real DB confirming
`/api/alerts`, `/api/alerts/live`, `/api/history`, `/api/history/stats`,
and full Registry CRUD (add/edit-with-rename/lookup/delete) all work and
share the same DB-backed source (`alert_manager`, `detections` table,
`vehicle_registry` table). No regression was found in this session's
testing (all 75 files + 7 pages + API route groups still pass).

**Reports page**

Confirmed still a stub (`reports.html`, ~16 lines) — this is the one
item from the original 6-issue list not yet built. Out of scope for this
theme-focused fix; ready as the next task.
