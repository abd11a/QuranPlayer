# QuranPlayer v0.2.0 — dual playback modes and window dragging

Baseline: verified QuranPlayer v0.1.1 full source. WindowSurfaceDrag reused verbatim from RemindUs v0.7.0.19.

## Changes

- Two mutually exclusive mode buttons: By Reciter (startup default) and By Surah. The splitter flips; the right table always has playback controls. Both retain the original Surah names and Meaning column.
- By Reciter: canonical Surah order for one reciter. By Surah: configuration order of reciters for one selected Surah. Missing local files are omitted, online catalogs remain unprobed. No Repeat stops at the end; Repeat One repeats the exact recording; Repeat All wraps the active sequence.
- Mode change reanchors the active/retained sequence to the current reciter/Surah and keeps the exact occurrence; it does not call the media engine. If a search would hide the current recording it is cleared. No sequence exists on fresh startup; flipping then preserves browsed selections where available, without autoplay.
- Passive-surface dragging using RemindUs WindowSurfaceDrag; interactive controls are excluded. Mode-aware Previous/Next accessible labels (including the existing attempted Windows toolbar).
- Existing QSettings keys, configuration grammar, `--load`, dark QSS, icons, audio engine, seek bar, streaming policy/gateway, and build scripts retained. No new dependencies. A config reorder is now a meaningful reload change because it defines By Surah order; it stops the current sequence just like other reciter-definition changes.

## Apply patch

Close QuranPlayer. Keep the existing directory and extract the incremental ZIP directly into it, replacing the included files. The patch excludes reciters.config, media, ICO and unchanged build scripts. Run `python quranplayer.py` or your usual `--load` command; rebuild using your existing scripts if running the executable. Back up the current source or retain v0.1.1 for rollback. Full source includes only the original starter configuration, not a live user library.

## Validation

22 headless tests passed, plus Python compilation, Bash syntax and source comparison. Qt unavailable in this environment: native GUI layout/drag, audio continuity, real streaming, executable builds and Windows/Fedora acceptance outstanding. Persistent green taskbar icon was confirmed in v0.1.1 by the user; thumbnail controls did not appear and remain deferred.
