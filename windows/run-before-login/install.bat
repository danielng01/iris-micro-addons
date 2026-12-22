@echo off
setlocal EnableExtensions

REM Request administrator privileges
fltmc >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

set "TASK=run-iris-micro-before-login"
set "SCRIPT=%~dp0run-iris-micro-before-login.bat"

REM Detect user SID
for /f "tokens=2 delims=," %%S in ('whoami /user /fo csv /nh') do (
    set "TARGET_SID=%%~S"
)

if not defined TARGET_SID (
    echo Failed to detect user SID.
    pause
    exit /b 1
)

REM Save SID for SYSTEM startup
> "%~dp0user.sid" echo %TARGET_SID%

echo Target user SID: %TARGET_SID%

REM Remove previous task
schtasks /end /tn "%TASK%" >nul 2>&1
schtasks /delete /tn "%TASK%" /f >nul 2>&1

REM Create startup task
schtasks /create ^
 /tn "%TASK%" ^
 /tr "\"%SCRIPT%\"" ^
 /sc onstart ^
 /ru SYSTEM ^
 /rl HIGHEST ^
 /f

if errorlevel 1 (
    echo Installation failed.
    pause
    exit /b 1
)

REM Configure task settings
powershell -NoProfile -Command "$ErrorActionPreference='Stop'; Set-ScheduledTask -TaskName '%TASK%' -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -StartWhenAvailable -MultipleInstances IgnoreNew)"

if errorlevel 1 (
    echo Failed to configure task settings.
    pause
    exit /b 1
)

REM Run immediately
schtasks /run /tn "%TASK%"

if errorlevel 1 (
    echo Failed to start task.
    pause
    exit /b 1
)

timeout /t 3 /nobreak >nul

schtasks /query /tn "%TASK%" /v /fo list

echo.
echo Debug log:

if exist "%~dp0debug.log" (
    type "%~dp0debug.log"
) else (
    echo No debug log created.
)

pause