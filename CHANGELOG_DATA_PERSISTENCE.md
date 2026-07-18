# VisionGuard AI — Data Persistence Fix
## Root Cause Audit & Patches

---

## Root Cause Summary

The database schema, alert UI backend (`/api/history*`, `/api/alerts*`),
and dashboard stats endpoints **already existed and were correctly
implemented**. The reason Dashboard/Alerts/History pages appeared empty
was **four silent bugs**, all sharing the same failure pattern: an
exception or wrong-method-call was swallowed by a broad `except Exception`,
so the pipeline kept running normally but **zero rows were ever written
or updated**.

---

## Bug 1 — Detections never persisted (root cause of issues #6,#8–12)

**File:** `backend/verification/vehicle_verifier.py`, `_flush_detections()`

```python
# BEFORE (raises TypeError, swallowed by except):
execute_write("INSERT INTO detections (...) VALUES (...)", rows, many=True)

# AFTER:
execute_many("INSERT INTO detections (...) VALUES (...)", rows)
```

`execute_write(sql, params)` has no `many` parameter — calling it with
`many=True` raised `TypeError`, caught by `except Exception as e:
logger.error(...)`. The detections table received **zero rows**, ever.
`execute_many()` (already existed in `db_manager.py`, just unused) performs
a real `executemany()`.

---

## Bug 2 — Alerts never created (root cause of issues #7,#14)

**File:** `backend/verification/vehicle_verifier.py`, `_trigger_alerts()`

```python
# BEFORE (AttributeError — method doesn't exist, swallowed by except):
created = alert_manager.create_alert(alert_type=..., severity=..., ...)

# AFTER:
created = alert_manager.maybe_trigger(
    plate_number=..., vehicle_status=..., alert_type=..., message=...
)
```

`AlertManager` has `maybe_trigger()` and `trigger_tint/unregistered/
blacklisted/expired/repeat_offender` — but no `create_alert()`. Every call
raised `AttributeError`, caught by `except Exception as e: logger.error(...)`.
**Zero alert rows were ever written**, so `/api/alerts`, `/api/alerts/live`,
and dashboard alert counters were always empty (issue #14: "Alert counters
do not match actual detections" — they showed 0 vs actual non-zero
detections).

### Companion fix — severity mapping
`AlertManager._severity_for_status()` only recognized `BLACKLISTED`,
`REPEAT_OFFENDER`, `TINT_VIOLATION` as alert_types. `vehicle_verifier.py`
produces `BLACKLISTED_VEHICLE`, `UNREGISTERED_VEHICLE`,
`EXPIRED_REGISTRATION`, `SUSPICIOUS_VEHICLE`, `ILLEGAL_TINT`,
`REPEAT_OFFENDER`. Extended the mapping so severities are correct for all
six alert_types produced by the verifier.

---

## Bug 3 — Alert resolve/resolve-all always failed silently

**Files:** `backend/database/db_manager.py` (new `execute_update()`),
`backend/alerts/alert_manager.py`

```python
# BEFORE:
rows = execute_write("UPDATE alerts SET is_resolved=1 WHERE alert_id=?", (alert_id,))
return rows > 0   # rows = cursor.lastrowid, which is 0 for UPDATE — ALWAYS False
```

`execute_write()` returns `cursor.lastrowid`, meaningful only for `INSERT`.
For `UPDATE`, sqlite3 returns 0/None — `resolve_alert()` always returned
`False` (→ `/api/alerts/<id>/resolve` always responded `404 "Alert not
found"` even on success), and `resolve_all()` always returned `0`
(→ "Resolved 0 alerts." regardless of actual count).

**Fix:** new `execute_update()` returns `cursor.rowcount`. Both methods
now use it.

---

## Bug 4 — DELETE /api/registry/<plate> always returned 404

**File:** `backend/routes/verification_routes.py`, `delete_vehicle()`

Same `lastrowid`-on-DELETE bug as Bug 3. Fixed with `execute_update()`.

---

## Verification

End-to-end test (temp DB, full schema init):
```
vv.verify(track_id=1, plate_text="XYZ999", tint_result=IllegalTint, ...)
vv._flush_detections()

→ detections table: 1 row  (plate=XYZ999, alert_level=CRITICAL, tint=Illegal Dark Tint)
→ alerts table:      2 rows (UNREGISTERED_VEHICLE/HIGH, ILLEGAL_TINT/WARNING)

resolve_alert(1)  -> True   (was: False)
resolve_alert(999)-> False  (nonexistent — correct)
resolve_all()     -> 1      (was: 0)
DELETE registry   -> rowcount=1 (was: always 404)
```

`/api/stats`, `/api/history`, `/api/history/stats`, `/api/alerts`,
`/api/alerts/live`, `/api/detections/recent` all verified against the
populated DB — all return correct, non-zero data.

---

## Files Modified

| File | Change |
|---|---|
| `backend/database/db_manager.py` | Added `execute_update()` (returns `rowcount`) |
| `backend/verification/vehicle_verifier.py` | Fixed `_flush_detections()` (`execute_many`), fixed `_trigger_alerts()` (`maybe_trigger`) |
| `backend/alerts/alert_manager.py` | Extended `_severity_for_status()`; fixed `resolve_alert()`/`resolve_all()` |
| `backend/routes/verification_routes.py` | Fixed `DELETE /api/registry/<plate>` |

## Files NOT Modified (already correct, confirmed by audit)

- `backend/database/db_init.py` — schema for `detections`, `alerts`,
  `snapshots`, `vehicle_registry` all correct
- `backend/routes/verification_routes.py` — `/api/history`,
  `/api/history/stats`, `/api/history/export`, `/api/alerts`,
  `/api/alerts/live` routes all correctly implemented and registered
- `frontend/templates/history.html`, `alerts.html`, `dashboard.html` —
  already wired to the correct endpoints
