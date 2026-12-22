@echo off
setlocal

REM Request administrator privileges when run manually
fltmc >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

set "LOG=%~dp0debug.log"
set "PSEXEC=%~dp0PsExec64.exe"
set "EXE=%~dp0iris-micro.exe"

REM Configuration
set "TEMPERATURE=2600"
set "BRIGHTNESS=65"

set "RETRY_DELAY=2"
set "MAX_RETRIES=60"
set "ATTEMPT=0"

call :main >> "%LOG%" 2>&1
exit /b %errorlevel%

:main

echo ====================================
echo Started: %date% %time%
echo Directory: %CD%

whoami

if not exist "%PSEXEC%" (
    echo ERROR: PsExec64.exe not found.
    exit /b 1
)

if not exist "%EXE%" (
    echo ERROR: iris-micro.exe not found.
    exit /b 1
)

:retry

set /a ATTEMPT+=1
set "SESSION_ID="

echo.
echo [%date% %time%] Attempt %ATTEMPT%/%MAX_RETRIES%

query session

REM Detect physical console session using Windows API
for /f "delims=" %%S in ('powershell -NoProfile -Command "Add-Type -Name Native -Namespace Win32 -MemberDefinition '[System.Runtime.InteropServices.DllImport(\"kernel32.dll\")] public static extern uint WTSGetActiveConsoleSessionId();'; [Win32.Native]::WTSGetActiveConsoleSessionId()"') do set "SESSION_ID=%%S"

if not defined SESSION_ID (
    echo Unable to detect console session.
    goto wait
)

REM 0xFFFFFFFF means no console session is attached
if "%SESSION_ID%"=="4294967295" (
    echo Console session not ready.
    goto wait
)

if "%SESSION_ID%"=="0" (
    echo Session 0 detected. Waiting for console.
    goto wait
)

echo Detected console session: %SESSION_ID%
echo Starting Iris Micro...

"%PSEXEC%" -accepteula -nobanner -s -i %SESSION_ID% "%EXE%" %TEMPERATURE% %BRIGHTNESS%

set "RESULT=%errorlevel%"

echo Exit code: %RESULT%

if "%RESULT%"=="0" (
    echo Iris Micro exited successfully.
    echo Finished: %date% %time%
    exit /b 0
)

echo Application execution failed.

:wait

if %ATTEMPT% GEQ %MAX_RETRIES% (
    echo ERROR: Maximum retries reached.
    exit /b 1
)

echo Retrying in %RETRY_DELAY% seconds...

powershell -NoProfile -Command "Start-Sleep -Seconds %RETRY_DELAY%"

goto retry