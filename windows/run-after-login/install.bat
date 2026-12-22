@echo off
setlocal

:: Request administrator privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

cd /d "%~dp0"

set "TASK=run-iris-micro-before-login"

:: Remove previous SYSTEM task
schtasks /delete /tn "%TASK%" /f >nul 2>&1

:: Create interactive user task
schtasks /create ^
 /tn "%TASK%" ^
 /tr "cmd.exe /c \"%~dp0run-iris-micro-before-login.bat\"" ^
 /sc onlogon ^
 /ru "%USERDOMAIN%\%USERNAME%" ^
 /it ^
 /rl HIGHEST ^
 /f

if errorlevel 1 (
    echo Installation failed.
    pause
    exit /b 1
)

:: Allow execution on battery power
powershell -NoProfile -Command "Set-ScheduledTask -TaskName '%TASK%' -Settings (New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero))"

:: Run immediately
schtasks /run /tn "%TASK%"

echo Installation complete.
pause