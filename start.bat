@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
if not exist "frontend\dist\index.html" goto missing
where ffmpeg >nul 2>nul || goto missing
where ffprobe >nul 2>nul || goto missing
"%CD%\.venv\Scripts\python.exe" -m scripts.launch %*
if errorlevel 1 goto missing
exit /b 0
:missing
echo Check FFmpeg, port 8000 and Python. Run setup.bat first. See docs\Guide.md.
exit /b 1
