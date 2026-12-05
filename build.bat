@echo off
setlocal
cd /d "%~dp0" || exit /b 1

python -m PyInstaller --noconfirm --clean --onefile --windowed --name QuranPlayer --icon QuranPlayer.ico quranplayer.py
if errorlevel 1 exit /b 1

if not exist "dist\reciters.config" (
    copy "reciters.config" "dist\reciters.config" >nul
    if errorlevel 1 exit /b 1
)

echo Build complete: dist\QuranPlayer.exe
