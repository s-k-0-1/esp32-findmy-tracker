@echo off
title Start Tracker
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-tracker.ps1"
echo.
pause