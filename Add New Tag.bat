@echo off
title Add a new Find My tag
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0add-tag.ps1"
echo.
pause
