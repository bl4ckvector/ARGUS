@echo off
setlocal enabledelayedexpansion

:: ============================================================
::  Argus | Ticketing System — Auto-start
::
::  USAGE:
::    start_argus.bat            — Start the server now
::    start_argus.bat register   — Register as a Windows startup task (requires Admin)
::    start_argus.bat unregister — Remove the startup task (requires Admin)
::
::  To run at boot with no login required, use Task Scheduler:
::    Trigger  : At startup
::    Action   : start_argus.bat
::    Run as   : SYSTEM  (or a service account with Python access)
::    Settings : Run whether user is logged on or not
::
::  Or just run:  start_argus.bat register  (as Administrator)
:: ============================================================

:: ── Configuration ─────────────────────────────────────────
:: Compiled exe (Nuitka build — recommended for production):
set ARGUS_DIR=D:\ZBU_DEV\ARGUS_server
set ARGUS_EXE=%ARGUS_DIR%\argus_server.exe

:: Source / dev mode (set USE_SOURCE=1 to run via Python instead):
set USE_SOURCE=1
set SOURCE_DIR=D:\ZBU_DEV\ARGUS
set PYTHON=python

:: Task Scheduler task name (used by register/unregister):
set TASK_NAME=ArgusServer
:: ──────────────────────────────────────────────────────────

:: Route subcommands before any path checks
if /i "%1"=="register"   goto :register
if /i "%1"=="unregister" goto :unregister

:: ── Locale-independent date (YYYYMMDD) via wmic ───────────
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set _DT=%%I
set LOG_DATE=%_DT:~0,8%
if "%LOG_DATE%"=="" set LOG_DATE=00000000

set LOG_DIR=%ARGUS_DIR%\logs
set LOG_FILE=%LOG_DIR%\argus_%LOG_DATE%.log

:: ── Select mode ───────────────────────────────────────────
if "%USE_SOURCE%"=="1" (
    set ARGUS_DIR=%SOURCE_DIR%
    set LAUNCH_CMD=%PYTHON% run_server.py
    set CHECK_FILE=%SOURCE_DIR%\run_server.py
) else (
    set LAUNCH_CMD=%ARGUS_EXE%
    set CHECK_FILE=%ARGUS_EXE%
)

:: ── Pre-flight checks ─────────────────────────────────────
if not exist "%ARGUS_DIR%" (
    echo ERROR: ARGUS_DIR not found: %ARGUS_DIR%
    echo        Check that the drive is mapped and the path is correct.
    pause
    exit /b 1
)

if not exist "%CHECK_FILE%" (
    echo ERROR: Launch target not found: %CHECK_FILE%
    pause
    exit /b 1
)

if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

if "%USE_SOURCE%"=="1" (
    %PYTHON% --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python not found on PATH.
        pause
        exit /b 1
    )
)

:: Rotate: keep the 14 most-recent log files, delete older ones
for /f "skip=14 delims=" %%F in ('dir /b /o-d "%LOG_DIR%\argus_*.log" 2^>nul') do del "%LOG_DIR%\%%F" >nul 2>&1

:: ── Launch ────────────────────────────────────────────────
echo [%date% %time%] Starting Argus Server... >> "%LOG_FILE%"

start "Argus Server" /D "%ARGUS_DIR%" /MIN cmd /c "%LAUNCH_CMD% 1>>%LOG_FILE% 2>&1"

echo Argus Server launched successfully.
echo Log: %LOG_FILE%
echo Window will close in 5 seconds...
timeout /t 5 >nul
exit /b 0

:: ── Register with Task Scheduler ──────────────────────────
:register
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: Administrator privileges required.
    echo        Right-click start_argus.bat and choose "Run as administrator".
    pause
    exit /b 1
)

echo Registering "%TASK_NAME%" with Task Scheduler...

schtasks /create ^
    /tn "%TASK_NAME%" ^
    /tr "\"%~f0\"" ^
    /sc onstart ^
    /ru SYSTEM ^
    /rl HIGHEST ^
    /delay 0001:00 ^
    /f >nul

if errorlevel 1 (
    echo ERROR: Failed to create scheduled task.
    pause
    exit /b 1
)

echo.
echo SUCCESS: Argus Server will now start automatically at system boot.
echo   Task name : %TASK_NAME%
echo   Script    : %~f0
echo   Trigger   : At startup (1-minute delay)
echo   Runs as   : SYSTEM
echo.
echo To remove: start_argus.bat unregister  (as Administrator)
pause
exit /b 0

:: ── Unregister from Task Scheduler ────────────────────────
:unregister
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: Administrator privileges required.
    echo        Right-click start_argus.bat and choose "Run as administrator".
    pause
    exit /b 1
)

schtasks /query /tn "%TASK_NAME%" >nul 2>&1
if errorlevel 1 (
    echo INFO: No scheduled task named "%TASK_NAME%" found — nothing to remove.
    pause
    exit /b 0
)

schtasks /delete /tn "%TASK_NAME%" /f >nul
if errorlevel 1 (
    echo ERROR: Failed to remove scheduled task.
    pause
    exit /b 1
)

echo SUCCESS: Startup task "%TASK_NAME%" has been removed.
pause
exit /b 0
