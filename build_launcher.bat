@echo off
setlocal enabledelayedexpansion

:: ============================================================
::  Argus | Launcher Exe Build Script
::
::  Produces a single standalone exe the team can double-click
::  to open Argus in their browser.
::
::  Output: dist\Open_Argus.exe
::  Share this file with the team — no Python or server needed.
:: ============================================================

set PROJECT_DIR=%~dp0
set OUTPUT_DIR=%PROJECT_DIR%dist

:: ── Redirect TEMP to avoid domain-policy write block ──────
set LOCAL_TEMP=%PROJECT_DIR%build_tmp
if not exist "%LOCAL_TEMP%" mkdir "%LOCAL_TEMP%"
set TEMP=%LOCAL_TEMP%
set TMP=%LOCAL_TEMP%

:: ── Pre-flight ────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 ( echo [ERROR] Python not found. & pause & exit /b 1 )

python -m nuitka --version >nul 2>&1
if errorlevel 1 ( echo [ERROR] Nuitka not installed. Run: pip install nuitka ordered-set zstandard & pause & exit /b 1 )

:: ── Clean previous build ──────────────────────────────────
if exist "%OUTPUT_DIR%\Open_Argus.exe"    del "%OUTPUT_DIR%\Open_Argus.exe"
if exist "%PROJECT_DIR%open_argus.build"  rd /s /q "%PROJECT_DIR%open_argus.build"
if exist "%PROJECT_DIR%open_argus.onefile-build" rd /s /q "%PROJECT_DIR%open_argus.onefile-build"

if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

:: ── Compile ───────────────────────────────────────────────
echo Building Argus Launcher...

python -m nuitka ^
    --onefile ^
    --windows-console-mode=disable ^
    --output-filename=Open_Argus ^
    --output-dir=%OUTPUT_DIR% ^
    open_argus.py

if errorlevel 1 (
    echo.
    echo [ERROR] Build FAILED. Check output above.
    if exist "%LOCAL_TEMP%" rd /s /q "%LOCAL_TEMP%"
    pause & exit /b 1
)

:: ── Cleanup ───────────────────────────────────────────────
if exist "%LOCAL_TEMP%"                          rd /s /q "%LOCAL_TEMP%"
if exist "%PROJECT_DIR%open_argus.build"         rd /s /q "%PROJECT_DIR%open_argus.build"
if exist "%PROJECT_DIR%open_argus.onefile-build" rd /s /q "%PROJECT_DIR%open_argus.onefile-build"

:: ── Write the URL config file next to the exe ────────────
echo http://tickets.zebufx.zebuanimation.local:8002> "%OUTPUT_DIR%\argus_url.txt"

:: ── Done ──────────────────────────────────────────────────
echo.
echo  ============================================
echo  BUILD COMPLETE
echo  Launcher : %OUTPUT_DIR%\Open_Argus.exe
echo  URL file : %OUTPUT_DIR%\argus_url.txt
echo  ============================================
echo  Share BOTH files with the team (keep them in the same folder).
echo  To change the server URL later, just edit argus_url.txt —
echo  no recompile needed.
echo.
pause
