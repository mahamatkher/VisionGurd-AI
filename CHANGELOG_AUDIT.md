# VisionGuard AI — Production Audit Patch
## 7 Issues Fixed

---

### ISSUE 1 — Adaptive Blur Threshold
**Files:** `config/settings.py`, `backend/ocr/plate_localizer.py`

- Replaced fixed `BLUR_LAPLACIAN_THRESH = 60` with area-scaled thresholds:
  - `MIN_BLUR_SMALL = 60.0`  (area < 9000 px²)
  - `MIN_BLUR_MEDIUM = 45.0` (9000 ≤ area < 20000 px²)
  - `MIN_BLUR_LARGE = 30.0`  (area ≥ 20000 px²)
- New `PlateLocalizer._adaptive_blur_threshold(crop_area)` returns the
  correct threshold for a given crop.
- New log line: `OCR Blur Check: area=18200 laplacian=52.5 threshold=45 accepted=True`
- `BLUR_LAPLACIAN_THRESH` retained as alias = `MIN_BLUR_SMALL` for backward compat.

---

### ISSUE 2 — Adaptive Glare Recovery Pipeline
**Files:** `config/settings.py`, `backend/tint/glare_corrector.py` (new),
`backend/tint/tint_engine.py`, `backend/tint/feature_analyzer.py`,
`backend/tint/tint_preprocessor.py`

- New `GlareCorrector` class implements:
  Detect glare → reflection suppression → gamma correction → CLAHE → continue.
- Three-tier behavior via `GLARE_SOFT_LIMIT=0.35` / `GLARE_HARD_LIMIT=0.70`:
  - `< soft` → process normally
  - `soft..hard` → `GlareCorrector.correct()` runs, analysis continues
  - `>= hard` → reject (was: always reject at old `GLARE_FRACTION_LIMIT=0.25`)
- New `glare_metrics` singleton tracks `glare_frames_detected/corrected/rejected`,
  exposed via `TintEngine.get_state_snapshot()["glare"]`.
- `feature_analyzer.py` and `tint_preprocessor.py` glare gates realigned to
  `GLARE_HARD_LIMIT` (post-correction check only).

---

### ISSUE 3 — Temporal ROI Persistence
**Files:** `config/settings.py`, `backend/tint/track_memory.py` (new),
`backend/tint/tint_engine.py`

- New `TrackMemory` class stores per-track `last_valid_roi`,
  `last_valid_window_mask`, `last_valid_confidence`, `last_seen_frame`.
- On ROI extraction failure, `try_reuse(tid, current_frame)` returns the
  persisted ROI if `current_frame - last_seen_frame <= MAX_ROI_REUSE_FRAMES (10)`.
- Logs: `Track #157 using persisted ROI (age=N frames)`.
- New metrics `roi_reuse_count`, `roi_failures`, `roi_recovery_rate` exposed
  via `TintEngine.get_state_snapshot()["roi_memory"]`.

---

### ISSUE 4 — Dynamic Frame Scheduler
**Files:** `config/settings.py`, `backend/performance/frame_scheduler.py` (new),
`backend/detection/detector.py`, `backend/performance/system_monitor.py`

- New `AdaptiveFrameScheduler`:
  - `avg_inference_ms > 200` → `frame_skip += 1`
  - `avg_inference_ms < 120` → `frame_skip -= 1`
  - clamped to `[FRAME_SKIP_MIN=1, FRAME_SKIP_MAX=5]`
  - adjusts at most every `FRAME_SKIP_ADJUST_INTERVAL=30` frames (anti-oscillation)
- `detector.py` live-stream path now uses `self._scheduler.update(...)`
  instead of the static `DetectionConfig.FRAME_SKIP`. Video-file playback
  unaffected (`VideoConfig.PLAYBACK_FRAME_SKIP` unchanged).
- `SystemMonitor.set_frame_skip()` / snapshot field `frame_skip` exposes the
  current value to the dashboard.

---

### ISSUE 5 — Async OCR Worker
**Files:** `config/settings.py`, `backend/ocr/ocr_worker.py` (new),
`backend/ocr/alpr_engine.py`, `backend/detection/detector.py`

- New `OCRWorker` (queue.Queue + daemon threading.Thread) runs PaddleOCR
  inference off the detection critical path.
- `ALPREngine.process_frame()` now:
  1. Drains completed jobs from the *previous* frame(s) → feeds
     `PlateStabilizer.update()`/`mark_failed()` (unchanged voting/locking logic)
  2. Runs localization synchronously (cheap)
  3. Submits new OCR jobs non-blocking via `worker.submit()`
  4. Returns cached `PlateRecord`s immediately — never blocks on OCR
- New metrics `ocr_queue_size`, `ocr_avg_time`, `ocr_jobs_processed` in
  `ALPREngine.get_summary()`.
- `ALPREngine.shutdown()` stops the worker thread gracefully; called from
  `detector.py.stop()`.

---

### ISSUE 6 — Variant Ranking
**Files:** `config/settings.py`, `backend/ocr/plate_preprocessor.py`,
`backend/ocr/ocr_engine.py`

- `PreparedPlate` gains `variant_score: float`.
- New `PlatePreprocessor._score_variant(image, plate_area)`:
  `score = 0.4*sharpness + 0.3*contrast + 0.2*entropy + 0.1*plate_area`
  (each term normalized to [0,1]).
- `prepare()` now scores all generated variants, sorts best-first, and keeps
  only `TOP_K_VARIANTS=3`.
- `OCREngine.read_plate()`'s existing `OCR_MAX_VARIANTS` cap now operates on
  this pre-ranked list — the highest-scoring variants overall are used,
  not just the first N generated.

---

### ISSUE 7 — Shutdown Crash (`reset_cooldowns`)
**Files:** `backend/verification/vehicle_verifier.py`, `backend/detection/detector.py`

- Added `VehicleVerifier.reset_cooldowns()`:
  - clears `self.cooldowns` if present (per spec pattern)
  - calls `clear_session()` (per-session dedup state)
  - calls `alert_manager.clear_cooldowns()` (matches removed legacy verifier.py)
  - never raises
- `detector.py.stop()`: every cleanup call (`reset_cooldowns`, `ALPR.shutdown`,
  `stream_reconnector.deactivate`, `watchdog.deactivate`) individually
  wrapped in `try/except` — one failure can't prevent the others or crash
  CTRL+C / SIGINT / SIGTERM.
