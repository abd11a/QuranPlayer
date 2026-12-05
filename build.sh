#!/usr/bin/env bash
set -e
cd -- "$(dirname -- "$0")"

python3 -m PyInstaller --noconfirm --clean --onefile --windowed --name QuranPlayer quranplayer.py

if [[ ! -e dist/reciters.config ]]; then
    cp -- reciters.config dist/reciters.config
fi

echo "Build complete: dist/QuranPlayer"
