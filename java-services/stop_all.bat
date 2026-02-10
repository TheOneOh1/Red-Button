@echo off
REM =============================================================
REM stop_all.bat — Stop all mock Java services on Windows
REM Finds and kills java processes on ports 9001-9005.
REM =============================================================

echo [ISCD Test] Stopping mock services...
echo.

for %%P in (9001 9002 9003 9004 9005) do (
    echo Checking port %%P...
    for /f "tokens=5" %%A in ('netstat -aon ^| findstr :%%P ^| findstr LISTENING') do (
        echo   Killing PID %%A on port %%P
        taskkill /PID %%A /F >nul 2>&1
    )
)

echo.
echo [ISCD Test] All services stopped.
pause
