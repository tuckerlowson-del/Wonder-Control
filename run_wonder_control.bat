@echo off
setlocal
cd /d "%~dp0"
python "%~dp0src\wonder_control\app.py"
if errorlevel 1 pause
