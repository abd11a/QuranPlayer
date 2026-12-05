![Release](https://img.shields.io/github/v/release/abd11a/QuranPlayer?cacheSeconds=300)
![License](https://img.shields.io/github/license/abd11a/QuranPlayer?cacheSeconds=300)
![Downloads](https://img.shields.io/github/downloads/abd11a/QuranPlayer/total?cacheSeconds=300)
![Stars](https://img.shields.io/github/stars/abd11a/QuranPlayer?cacheSeconds=300)
![Last Commit](https://img.shields.io/github/last-commit/abd11a/QuranPlayer?cacheSeconds=300)
![Issues](https://img.shields.io/github/issues/abd11a/QuranPlayer?cacheSeconds=300)

# QuranPlayer v0.2.0

A lightweight, open-source desktop Quran audio player
supporting local recordings, secure online streaming
and comparative recitation listening.

![QuranPlayer — Main Interface](screenshots/QuranPlayer.png)

## Quick start

Use the same Python environment as RemindUs (PySide6, including Qt Multimedia and QtSvg). If needed, install PySide6 using `python -m pip install PySide6`. The parent release specifies PySide6>=6.12,<6.13.

Copy the tracked starter configuration to a local configuration before first launch or building. Do not overwrite an existing customized file.

Linux:

```sh
cp -n reciters.config.example reciters.config
python3 quranplayer.py
```

Windows (Command Prompt):

```bat
if not exist reciters.config copy reciters.config.example reciters.config
python quranplayer.py
```

The starter configuration includes 11 online reciter entries and commented local examples. Network availability and provider usage terms have not been independently verified. `reciters.config` is ignored by Git, so personal changes are not tracked.

To use your actual RemindUs reciter library and MP3s, run:

```sh
python quranplayer.py --load "D:\RemindUs\remindus.config"
```

On Fedora:

```sh
python3 quranplayer.py --load "$HOME/RemindUs/remindus.config"
```

Adjust the path to your actual configuration. Relative paths inside that configuration resolve under `media/` beside the selected configuration, not beside QuranPlayer. The original config is read-only from the application. Edit Config opens the OS-associated editor; Reload reads that same file. If the association is missing, edit it directly.

## Controls

Select a reciter and Surah, then press Play, double-click, or use the row play button. Browsing/searching alone does not stop playback. Explicit Play switches to the selected reciter/Surah. Previous and Next use the active sequence, which is independent of search results. **By Reciter** (the launch default) plays all available Surahs in canonical order for one reciter. **By Surah** plays a selected Surah across available reciters in configuration order. The two modes flip the panes; the right pane is always the playlist and has row Play/Pause buttons. Switching modes reorients the existing session around its current recording without calling the audio engine or changing its playback position. The selected Surah search is cleared only if it would hide that recording. A mode flip with no session preserves the browsed pair where available; no autoplay. With No Repeat, completion stops at the last entry in the current mode. Repeat One repeats the recording; Repeat All wraps the current sequence. Missing local recordings are omitted, and online availability is not pre-probed. Repeat cycles Off → One → All. The playlist can be collapsed; Always on Top is optional. Stop resets playback. Close while playing prompts for Stop & Close or Keep Playing. Volume, window geometry, repeat and pin state are saved using QSettings; reciter, Surah and position are saved separately per config file. Resume happens only when explicitly playing the remembered track and the backend supports seeking. No autoplay.

## Configuration

Recognizes `reciter(name=..., title="...", pattern="...")` and `allowed_play_domains="..."`; other commands are ignored. One declaration per line. Title is optional. Supports {n}, {nn}, {nnn}. Local media must be relative to `media/`; no absolute paths or parent traversal. Only existing local files appear in the library. Remote reciters list all 114 Surahs without pre-probing the server.

The RemindUs HTTPS gateway enforces the allowlist at the connection and redirect boundary, rejects private/nonpublic, multicast and reserved DNS results, pins connections to validated IP addresses, verifies TLS, and forwards HTTP Range requests. Empty allowlist denies all streaming. Remote audio is relayed through an ephemeral loopback endpoint without application-managed downloads. Seeking depends on the server and Qt backend. The repository starter configuration uses the user-approved provider list.

Relevant configuration errors reject playback; unrelated errors are ignored. Reload with changed reciter definitions, reciter order or allowlist stops the active sequence so revoked sources cannot keep playing; unchanged reload preserves it. A currently active local sequence retains its initial file list until a new selection is played. No configuration is rewritten.

Drag the window by the header, now-playing labels/card, unobstructed main background or footer/status labels. Interactive controls (including seeking, tables, scrolling and splitter) retain their usual behavior. Native system movement is preferred, with the original RemindUs fallback.

## Validation and limitations

See TEST_RESULTS_v0.2.0.txt for current validation and the earlier TEST_RESULTS files for historical tests. Source release, not a packaged executable. 22 headless tests and syntax compilation passed. Qt was unavailable in the original automated test environment. The user subsequently reported successful operation on Windows 11 and Fedora, including a Fedora executable build. This is user-reported acceptance, not an independently executed full multimedia test suite. No RemindUs files were modified. QuranPlayer is licensed under the GNU General Public License, version 3 (GPL-3.0-only); see LICENSE. The bundled and embedded Radix icons retain their MIT license; see THIRD_PARTY_NOTICES.md. Before distributing recordings or packaged dependencies, confirm the applicable rights and redistribution obligations. The software license does not grant rights to third-party audio recordings.

## Building and application icon (v0.1.0.1)

Use `build.bat` on Windows or `bash build.sh` on Linux, with PyInstaller installed. The Windows script embeds `QuranPlayer.ico` (the original green Radix Play glyph) in the executable. The Python source sets the same icon at application and window level, and registers a stable Windows AppUserModelID at startup. No extra runtime asset or dependency is required. Existing taskbar pins may need to be unpinned and pinned again after rebuilding; Windows shortcut/icon caching is outside the application. Native thumbnail playback buttons were attempted in v0.1.1 (see below); user reports that they do not appear, while the pinned green icon works. See TEST_RESULTS_v0.1.0.1.txt for this patch's validation.


## Windows taskbar integration (v0.1.1)

The window-level AppUserModelID and relaunch properties specify the correct icon, name, executable/script and absolute loaded configuration path. Unpin the old Python shortcut, run the updated script or rebuilt executable, and pin that running window. A direct source launch requires QuranPlayer.ico beside quranplayer.py for the pinned icon; the compiled executable uses its embedded icon resource. Keep that source folder or executable at its final location after pinning. No system cache deletion is required by the application.

The intended thumbnail toolbar contains Previous, Play/Pause, Stop and Next. User acceptance: persistent green pinned icon confirmed; thumbnail controls not working. Further integration work is deferred. Play/Pause controls the active recording even when browsing another reciter; when idle it uses the normal Playbox selection behavior. The taskbar progress indicator is green during known-duration playback, paused/yellow when paused, indeterminate for an active unknown-duration recording, and cleared when stopped or when paused with unknown duration. The shell controls are disabled during modal dialogs. Native integration uses ctypes and documented Windows shell interfaces, runs only on Windows, and logs failures without changing the playback engine. No new runtime dependency, configuration setting or CLI flag. SMTC/media keys are deferred.

See TEST_RESULTS_v0.1.1.txt. Mocked button/COM logic and static regression checks passed; native Windows thumbnail toolbar is known not to appear on the user’s installation; green pinned icon is confirmed by the user. Windows thumbnail controls remain deferred; other individual integration checks have not been independently verified.

## v0.2.0 headless tests

Run `python tests/test_v020.py` from the source tree. These tests execute the actual non-Qt source and selected Playbox methods with mocked widgets/audio calls; they do not require PySide6. See the validation section above for subsequent user-reported acceptance.
