@echo off
cd /d "%~dp0"
py media-toolkit.py
if errorlevel 1 pause
