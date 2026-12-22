@echo off
setlocal EnableExtensions

REM Detect current user SID before elevation
if not defined TARGET_SID (
    for /f "tokens=2 delims=," %%S in ('whoami /user /fo csv /nh') do (
        set "TARGET_SID=%%~S"
    )
)

REM Request administrator privileges
fltmc >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process cmd.exe -Verb RunAs -ArgumentList '/c set TARGET_SID=%TARGET_SID%&& call ""%~f0""'"
    exit /b
)

cd /d "%~dp0"

echo Detected user SID: %TARGET_SID%
echo Running Night Light as SYSTEM...
echo.

"%~dp0PsExec64.exe" -accepteula -nobanner -s "%~dp0night-light-system.exe" on 70 --sid %TARGET_SID%

echo.
echo Exit code: %errorlevel%

pause