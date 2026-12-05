# QuranPlayer v0.1.1

Baseline: QuranPlayer_v0.1.0.1_FULL_SOURCE.zip.

## Changes

- Add Windows window-level AppUserModelID, relaunch command, display name and icon properties; preserve the absolute loaded configuration path. The source launch uses the existing ICO if present; the PyInstaller build uses its embedded icon resource.
- Add native ITaskbarList3 thumbnail toolbar: Previous, Play/Pause, Stop, Next, dynamic enabled state and Radix icons.
- Add native taskbar progress (normal, paused, indeterminate, cleared).
- Route thumbnail actions to existing playback functions, with active-track Play/Pause semantics independent of browsing and no actions during modal dialogs.
- Windows-only integration, no new runtime dependencies, no configuration grammar change, no changes to original playback, secure gateway, QSS, or build scripts.

## Patch and rollback

Unpin the old Python/QuranPlayer shortcut, close QuranPlayer, back up the existing v0.1.0.1 folder, and extract the PATCH ZIP into that folder. The patch contains the changed source and documentation plus the existing ICO for convenience. It does not contain reciters.config, media or user data. Run the script as usual or rebuild using build.bat. Pin the updated running window, close and reopen via the pin, and check the loaded configuration. Hover over the taskbar preview to test transport and progress. Roll back by restoring your backup.

## Acceptance limitations

15 mocked/native-logic and static regression tests passed; Python compilation and Bash syntax passed. Real Windows COM calls, Qt GUI, icon creation, native messages, pinning, progress appearance, Explorer restart, Always on Top and PyInstaller packaging were not tested. Fedora runtime was not tested. The app is a source release candidate, not a verified Windows executable. SMTC and media-key support are not part of this release.
