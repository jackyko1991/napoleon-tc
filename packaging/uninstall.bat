@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Remove %*
set RC=%ERRORLEVEL%
pause
exit /b %RC%
