@echo off
cd /d "%~dp0"

REM call :main >> "%~dp0debug.log" 2>&1
REM exit /b %errorlevel%

REM :main

echo ====================================
echo Started: %date% %time%
echo Directory: %CD%
whoami

echo Starting application...

iris-micro.exe 2600 65

echo Exit code: %errorlevel%
echo Finished: %date% %time%
