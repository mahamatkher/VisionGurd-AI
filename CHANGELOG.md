# VisionGuard AI — Changelog
## Release: VisionGuardAI_Updated  |  Date: 2025-06-07

---

### NEW FILE: `backend/snapshots/cleanup_by_count.py`

Full implementation of file-count-based screenshot cleanup.

**What it does:**
- Scans `AppConfig.SCREENSHOTS_DIR` (recursively through month sub-folders)
- Counts all `.jpg` / `.jpeg` files
- If `total > CleanupConfig.MAX_SCREENSHOT_COUNT`:
  - Sorts all files ascending by `mtime` (oldest first)
  - Computes `excess = total - MAX_SCREENSHOT_COUNT`
  - Deletes only the oldest `excess` files
  - Always preserves the newest files
- Per-file errors are caught and logged individually (one bad file never aborts the run)
- Returns a result dict: `{total_before, total_after, deleted_count, skipped_count, dry_run, limit}`

**Public API:**
- `run_cleanup(base_dir=None) -> dict` — synchronous, returns stats
- `run_cleanup_async(base_dir=None) -> None` — spawns a daemon thread, safe for hot-path use
- CLI: `python -m backend.snapshots.cleanup_by_count`

---

### MODIFIED: `config/settings.py`

**Added at bottom of file:**

```python
class CleanupConfig:
    MAX_SCREENSHOT_COUNT: int = 1000   # Hard ceiling on file count
    CLEANUP_SUBDIRS:      bool = True  # Scan month sub-folders
    FILE_EXTENSIONS:      tuple = ("jpg", "jpeg")
    DRY_RUN:              bool = False  # True = log only, no deletes
    CHECK_INTERVAL_SAVES: int  = 50    # Auto-check every N saves
```

All five knobs are documented inline with usage guidance.

---

### MODIFIED: `backend/snapshots/snapshot_manager.py`

Two targeted changes:

1. **Import line** — added `CleanupConfig` to the `config.settings` import  
   and added `from backend.snapshots.cleanup_by_count import run_cleanup_async`

2. **Trigger block** — replaced the old hard-coded `% 100` / `threading.Thread(target=self._cleanup_oldest)` trigger with:
   ```python
   if count % CleanupConfig.CHECK_INTERVAL_SAVES == 0:
       run_cleanup_async(self._base_dir)
   ```
   The interval is now driven by `CleanupConfig.CHECK_INTERVAL_SAVES` (default 50).  
   The dedicated `run_cleanup_async()` function handles thread creation.  
   The old private `_cleanup_oldest()` method is **retained** (used by `VerificationConfig`-driven logic elsewhere).

---

### UNCHANGED FILES
All other project files are unmodified. No existing logic, routes,
templates, or database code was touched.

---

### HOW TO CONFIGURE

Edit `config/settings.py` → `CleanupConfig`:

| Setting | Default | Effect |
|---|---|---|
| `MAX_SCREENSHOT_COUNT` | `1000` | Change to raise/lower the ceiling |
| `DRY_RUN` | `False` | Set `True` to preview deletions without removing files |
| `CHECK_INTERVAL_SAVES` | `50` | How often the auto-check fires (lower = more frequent) |
| `CLEANUP_SUBDIRS` | `True` | `False` to scan root folder only |
| `FILE_EXTENSIONS` | `("jpg","jpeg")` | Add `"png"` if you switch snapshot format |

### EXAMPLE LOG OUTPUT

```
INFO  [CleanupByCount] Scan complete | found=1050 | limit=1000 | dry_run=False
WARN  [CleanupByCount] Limit exceeded by 50 file(s). Deleting 50 oldest screenshot(s).
DEBUG [CleanupByCount] Deleted: screenshots/2024-01/vehicle_ABC123_track1_20240115_143000.jpg
...
INFO  [CleanupByCount] Done | before=1050 | deleted=50 | skipped=0 | after=1000 | limit=1000
```
