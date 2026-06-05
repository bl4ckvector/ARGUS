@echo off
setlocal enabledelayedexpansion

:: ============================================================
::  Argus | Ticketing System — Auto-start
::  Place a shortcut to this file in the Windows Startup folder:
::    C:\ProgramData\Microsoft\Windows\Start Menu\Programs\StartUp
::
::  For true boot-time start with no login, use Task Scheduler:
::    Trigger  : At startup
::    Action   : Start a program -> this .bat file
::    Run as   : SYSTEM  (or a service account with Python access)
::    Settings : Run whether user is logged on or not
:: ============================================================

:: ── Configuration ─────────────────────────────────────────
:: Compiled exe (Nuitka build — recommended for production):
set ARGUS_DIR=Q:\METAL\tools\ARGUS_server
set ARGUS_EXE=%ARGUS_DIR%\argus_server.exe

:: Source / dev mode (set USE_SOURCE=1 to run via Python instead):
set USE_SOURCE=0
set SOURCE_DIR=Q:\METAL\tools\ARGUS
set PYTHON=python
:: ──────────────────────────────────────────────────────────

:: Locale-independent date (YYYYMMDD) via wmic
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value 2^>nul') do set _DT=%%I
set LOG_DATE=%_DT:~0,8%
if "%LOG_DATE%"=="" set LOG_DATE=00000000

set LOG_DIR=%ARGUS_DIR%\logs
set LOG_FILE=%LOG_DIR%\argus_%LOG_DATE%.log

:: ── Pre-flight checks ──────────────────────────────────────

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
