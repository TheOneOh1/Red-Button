@echo off
REM =============================================================
REM start_all.bat — Compile and start all mock Java services
REM Each service runs in its own console window.
REM =============================================================

echo [ISCD Test] Compiling MockService.java...
javac MockService.java
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Java compilation failed. Make sure JDK is installed.
    pause
    exit /b 1
)
echo [ISCD Test] Compilation successful.
echo.

echo [ISCD Test] Starting mock services...
echo.

start "user-service (9001)" cmd /k "java MockService 9001 user-service"
timeout /t 1 >nul

start "order-service (9002)" cmd /k "java MockService 9002 order-service"
timeout /t 1 >nul

start "payment-service (9003)" cmd /k "java MockService 9003 payment-service"
timeout /t 1 >nul

start "notification-service (9004)" cmd /k "java MockService 9004 notification-service"
timeout /t 1 >nul

start "inventory-service (9005)" cmd /k "java MockService 9005 inventory-service"

echo.
echo [ISCD Test] All 5 mock services started!
echo [ISCD Test] Each service is running in its own window.
echo [ISCD Test] Close this window or the individual service windows to stop them.
echo.
pause
