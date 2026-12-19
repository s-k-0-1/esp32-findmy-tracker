@echo off
title Stop Tracker
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0stop-tracker.ps1"
echo.
pause