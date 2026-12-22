@echo off

:: Request administrator privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

:: Set working directory
cd /d "%~dp0"

:: Register startup task
schtasks /create ^
 /tn "run-iris-micro-before-login" ^
 /tr "cmd.exe /c \"%~dp0run-iris-micro-before-login.bat\"" ^
 /sc onstart ^
 /ru SYSTEM ^
 /rl HIGHEST ^
 /f

if errorlevel 1 (
    echo Installation failed.
) else (
    echo Installation successful.
    echo Iris Micro will start before Windows login.
)

pause