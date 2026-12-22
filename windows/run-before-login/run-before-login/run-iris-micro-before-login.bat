@echo off
setlocal EnableExtensions
cd /d "%~dp0"

REM Configuration
set "NIGHT_LIGHT_EXE=%~dp0night-light-system.exe"
set "NIGHT_LIGHT_STRENGTH=70"
set "NIGHT_LIGHT_DISABLE_DELAY=5"
set "RETRY_DELAY=1"
set "ENABLE_LOG=0"
set "LOG=%~dp0debug.log"

REM Read saved user SID
if exist "%~dp0user.sid" (
    set /p TARGET_SID=<"%~dp0user.sid"
)

if "%ENABLE_LOG%"=="1" (
    call :main >> "%LOG%" 2>&1
) else (
    call :main >nul 2>&1
)
exit /b %errorlevel%

:main

echo ====================================
echo [%date% %time%] Started
whoami
echo Target SID: %TARGET_SID%

if not exist "%NIGHT_LIGHT_EXE%" (
    echo ERROR: Night Light executable not found.
    exit /b 1
)

if not defined TARGET_SID (
    echo ERROR: User SID not found.
    exit /b 1
)

echo [%date% %time%] Enabling Night Light

"%NIGHT_LIGHT_EXE%" on %NIGHT_LIGHT_STRENGTH% --sid %TARGET_SID%

if errorlevel 1 exit /b 1

:watch

powershell -NoProfile -Command "if (Get-Process -Name 'iris','iris-mini*' -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"

if not errorlevel 1 goto iris_detected

powershell -NoProfile -Command "Start-Sleep -Seconds %RETRY_DELAY%"

goto watch

:iris_detected

echo [%date% %time%] Iris detected

powershell -NoProfile -Command "Start-Sleep -Seconds %NIGHT_LIGHT_DISABLE_DELAY%"

"%NIGHT_LIGHT_EXE%" off --sid %TARGET_SID%

exit /b %errorlevel%