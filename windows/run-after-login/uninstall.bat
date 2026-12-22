@echo off

:: Request administrator privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

:: Set working directory
cd /d "%~dp0"

schtasks /delete /tn "run-iris-micro-before-login" /f
pause