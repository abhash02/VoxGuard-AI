@echo off
setlocal
cd /d "%~dp0"
if not exist voxguard.pid (
 echo VoxGuard is not running.
 exit /b 0
)
copy /y voxguard.pid voxguard.stop >nul
powershell -NoProfile -Command "for($i=0;$i -lt 60;$i++){if(!(Test-Path 'voxguard.pid')){Write-Output 'VoxGuard stopped'; exit 0}; Start-Sleep -Milliseconds 250}; Write-Output 'Waiting for work to finish or stale PID. Check the server terminal.'; exit 1"
