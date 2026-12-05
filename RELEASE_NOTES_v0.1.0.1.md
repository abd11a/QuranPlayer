# QuranPlayer v0.1.0.1

Baseline: QuranPlayer v0.1.0 full source plus the previously supplied standalone build helpers.

- Set Qt application icon and Windows process AppUserModelID, retaining original green window icon.
- Add build-time multi-resolution ICO derived from the original Radix SVG (MIT notice retained in quranplayer.py).
- Update Windows build helper to embed the ICO; Linux helper unchanged.
- No configuration, playback, theme, or security changes. No new runtime dependency. Thumbnail playback controls deferred.

## Patch application

Close QuranPlayer. Back up the existing source directory, then extract the PATCH ZIP into it, replacing matching source/build/documentation files. The patch does not contain reciters.config, media, or user data. Run the script as usual, or rebuild with build.bat. If Windows retains a stale pinned icon, unpin the old shortcut and pin the rebuilt application. Roll back by restoring the backup.

Native Windows icon behavior and packaging are not yet tested.
