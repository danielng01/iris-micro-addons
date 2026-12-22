@echo off
setlocal

REM Request administrator privileges
fltmc >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

set "TASK=run-iris-micro-before-login"

REM Stop previous task
schtasks /end /tn "%TASK%" >nul 2>&1

REM Create SYSTEM startup task without delay
schtasks /create ^
 /tn "%TASK%" ^
 /tr "cmd.exe /c \"%~dp0run-iris-micro-before-login.bat\"" ^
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
powershell -NoProfile -Command "Set-ScheduledTask -TaskName '%TASK%' -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -StartWhenAvailable)"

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

echo.
echo Installation complete.
echo Startup delay: 0 seconds.
echo Target session: 1
echo Iris Micro is configured to run before login.

pause