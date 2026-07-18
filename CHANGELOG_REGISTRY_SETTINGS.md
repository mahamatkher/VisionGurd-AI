# VisionGuard AI — Registry Consolidation + Settings Page
## ISSUE 2 (Registry CRUD) and ISSUE 6 (Settings) Completed

---

## Part 1: Route Consolidation (prerequisite for Registry CRUD)

### Root cause
`backend/routes/registry_routes.py` and `backend/routes/verification_routes.py`
both defined `/api/registry`, `/api/registry/stats`, `/api/alerts`,
`/api/alerts/live`, `/api/alerts/stats`, `/api/alerts/<id>/resolve`,
`/api/alerts/resolve-all` — registered as separate blueprints
(`registry_bp` first, `ver_bp` second) in `app.py`. Werkzeug matched
`registry_bp`'s versions first, silently shadowing `ver_bp`'s versions of
the same routes.

`registry_routes.py` also imported `vehicle_verifier` from the OLD/removed
`backend.verification.verifier` module — a second, divergent
`VehicleVerifier` singleton (unused, but latent risk).

### Fix: consolidated into `verification_routes.py` (single source of truth)

| Endpoint | Kept shape (from) | Notes |
|---|---|---|
| `GET /api/registry` | ver_bp, **fixed** | Now honors `?limit=&offset=` (registry.html) AND `?page=&per_page=` |
| `POST /api/registry` | ver_bp, **fixed** | Accepts `plate_number`/`owner_name`/... (registry.html field names) and legacy `plate`/`owner`/... |
| `GET /api/registry/<plate>` | ver_bp | unchanged |
| `GET /api/registry/lookup/<plate>` | registry_bp (moved) | `{found: bool, ...}` — used by registry.js |
| `PUT /api/registry/<plate>` | ver_bp | legacy plate-keyed update, unchanged |
| `PUT /api/registry/<int:id>` | **new** | numeric-id edit (registry.html's `editingId`), supports plate rename |
| `DELETE /api/registry/<plate>` | ver_bp, **fixed** | now uses `execute_update()` |
| `DELETE /api/registry/plate/<plate>` | **new alias** | matches registry.html's `deleteVehicle()` |
| `GET /api/alerts` | ver_bp | unchanged (paginated) |
| `GET /api/alerts/live` | registry_bp shape | `{alerts:[...], stats:{...}}` — required by alerts.html |
| `GET /api/alerts/stats` | registry_bp shape | in-memory `alert_manager.get_stats()` |
| `POST /api/alerts/<id>/resolve` | ver_bp | unchanged |
| `POST /api/alerts/resolve-all` | ver_bp | now returns `{"resolved": N}` |
| `GET /api/detections` | registry_bp (moved) | supports `?format=csv` |
| `GET /api/detections/stats` | registry_bp (moved) | by_status/by_level breakdown |
| `GET /api/db/health` | registry_bp (moved) | |

### Deleted files
- `backend/routes/registry_routes.py` (fully consolidated)
- `backend/verification/verifier.py` (unused legacy duplicate of `vehicle_verifier.py`)

### app.py
- Removed `registry_bp` import/registration.

---

## Part 2: Registry CRUD bugs fixed

### Bug A — Pagination broken
`/api/registry` read `?page=&per_page=`, but `registry.html`'s
`loadRegistry()` sends `?limit=&offset=`. Every "page" silently returned
page 1. **Fixed**: route now reads `limit`/`offset` when present (with
`page`/`per_page` fallback), and fetches enough rows
(`max(200, offset+limit)`) to cover any requested page.

### Bug B — Add/Edit field-name mismatch
`registry.html`'s `saveVehicle()` POSTs `plate_number`/`owner_name`/
`registration_status`/`risk_level`/`vehicle_type`/`vehicle_color`/
`expiration_date` — `add_vehicle()` only read `plate`/`owner`/`status`/...
**Fixed**: both naming conventions now accepted (long-form checked first).

### Bug C — Edit (PUT) used numeric id, route expected plate string
`editingId = v.id` → `PUT /api/registry/${editingId}` (numeric) routed to
`update_vehicle(plate)` which called `upsert(plate="42", ...)` — would
create a garbage row. **Fixed**: new `PUT /api/registry/<int:vehicle_id>`
looks up the row by `id`, handles plate-number rename via `UPDATE ... SET
plate_number=? WHERE id=?` (since `upsert()` is keyed by plate_number),
then upserts the remaining fields.

### Bug D — Delete used wrong path
`deleteVehicle()` calls `DELETE /api/registry/plate/${plate}` — only
`DELETE /api/registry/<plate>` existed. **Fixed**: added alias route.

---

## Part 3: Settings Page (ISSUE 6) — built from scratch

### New: `settings` table (`backend/database/db_init.py`)
Key-value store: `key, category, value, value_type, updated_at`.

### New: `backend/settings/settings_manager.py`
- `SETTINGS_SCHEMA`: 23 settings across 4 categories (detection/source/
  alerts/system), each with `label`, `description`, `type`, and
  `min`/`max`/`step` or `options` for UI rendering + validation.
- Defaults pulled from existing `config.settings` classes
  (`DetectionConfig.CONFIDENCE_THRESHOLD`, `OCRConfig.OCR_MIN_CONFIDENCE`,
  `TintConfig.ILLEGAL_MAX_SCORE/NORMAL_MIN_SCORE`,
  `DetectionConfig.FRAME_SKIP` + `FRAME_SKIP_MIN/MAX`,
  `VerificationConfig.ALERT_COOLDOWN_SECONDS`, `AppConfig.LOG_LEVEL`).
- `get_all()`, `get_by_category()`, `get()`, `set()`, `save_many()`
  (validates ALL keys before writing ANY — no partial writes on error),
  `reset_category()`, `reset_all()`.
- Auto-seeds defaults into the `settings` table on first construction.

### New: `backend/routes/settings_routes.py` (`settings_bp`, `/api` prefix)
- `GET /api/settings` → `{values, schema}`
- `GET /api/settings/<category>`
- `POST /api/settings` → batch save, 400 on validation error (no partial writes)
- `POST /api/settings/reset`
- `POST /api/settings/reset/<category>`

### New: `frontend/templates/settings.html`
- 4 tabs (Detection / Source / Alerts / System), dynamically rendered
  from `/api/settings`'s schema.
- Toggle switches for bool settings, range sliders for numeric
  min/max settings, dropdowns for `options`-constrained settings,
  text inputs otherwise.
- Save/Reset-section/Reset-all wired to the new API, toast feedback
  via existing `#alert-toast-container`.

### CSS additions (`frontend/static/css/main.css`)
`.settings-tabs`, `.settings-tab`, `.settings-panel`,
`.settings-field-row`, `.settings-toggle` (switch), `.settings-range-value`.

---

## Verification

- 75 Python files: `ast.parse()` clean.
- App creates with zero duplicate route+method combinations.
- All 7 page routes (`/`, `/detections`, `/settings`, `/reports`,
  `/registry`, `/history`, `/alerts-page`) return 200 and contain
  expected content.
- All 16 API endpoint groups return 200.
- Full registry CRUD lifecycle tested end-to-end: add → edit (with plate
  rename) → lookup → delete, all via the exact request shapes
  `registry.html` sends.
- Settings: load → save → validate-reject-out-of-range → reset-category →
  reset-all, all verified against a real (temp) DB.
