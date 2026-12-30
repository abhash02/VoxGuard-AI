@echo off
setlocal
cd /d "%~dp0"
for %%i in (python node npm ffmpeg ffprobe) do (
 where %%i >nul 2>nul || (echo Missing %%i. See docs\Guide.md & exit /b 1)
)
python -c "import sys; assert (3,11)<=sys.version_info[:2]<=(3,12)" || (echo Install Python 3.12 & exit /b 1)
node -e "if (Number(process.versions.node.split('.')[0])<22) process.exit(1)" || (echo Install Node 24 LTS & exit /b 1)
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .venv\Scripts\python.exe exit /b 1
.venv\Scripts\python.exe -m pip install -r backend\requirements-lock-win.txt || exit /b 1
.venv\Scripts\python.exe -m pip check || exit /b 1
pushd frontend
call npm ci || exit /b 1
call npm run build || exit /b 1
popd
.venv\Scripts\python.exe scripts\download_model.py || echo Model unavailable. Retry download later.
echo Setup finished. Launch with start.bat
