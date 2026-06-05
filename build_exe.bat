@echo off
setlocal enabledelayedexpansion

:: ============================================================
::  Argus | Nuitka Build Script
::
::  Prerequisites:
::    pip install nuitka ordered-set zstandard
::    A C compiler must be available:
::      - Nuitka auto-downloads MinGW-w64 on first run (recommended), OR
::      - Install Visual Studio Build Tools with the C++ workload
::
::  Run from the project root (D:\ZBU_DEV\ARGUS):
::    build_exe.bat
::
::  Output:
::    dist\argus_server\argus_server.exe   <- the compiled binary
::    dist\argus_server\static\            <- bundled web assets
::    dist\argus_server\*.dll / *.pyd      <- Nuitka runtime
::
::  Deploy the entire dist\argus_server\ folder to the server.
::  The .env file must be placed manually next to argus_server.exe.
::  data\ and backups\ are created automatically on first launch.
:: ============================================================

set PROJECT_DIR=%~dp0
set DIST_DIR=%PROJECT_DIR%dist
set BUILD_NAME=argus_server

echo.
echo  Argus ^| Nuitka Build
echo  =============================================
echo  Project : %PROJECT_DIR%
echo  Output  : %DIST_DIR%\%BUILD_NAME%\
echo  =============================================
echo.

:: ── Redirect TEMP to a local writable folder ─────────────
:: Domain policy often blocks writes to AppData\Local\Temp.
:: GCC (MinGW) uses TEMP/TMP during compilation and will abort if it can't write there.
set LOCAL_TEMP=%PROJECT_DIR%build_tmp
if not exist "%LOCAL_TEMP%" mkdir "%LOCAL_TEMP%"
set TEMP=%LOCAL_TEMP%
set TMP=%LOCAL_TEMP%
echo Using build temp: %LOCAL_TEMP%

:: ── Pre-flight: Python ────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found on PATH.
    pause & exit /b 1
)

:: ── Pre-flight: Nuitka ───────────────────────────────────
python -m nuitka --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Nuitka not installed. Run:  pip install nuitka ordered-set zstandard
    pause & exit /b 1
)

:: ── Clean previous build ──────────────────────────────────
if exist "%DIST_DIR%\run_server.dist" (
    echo Removing previous build...
    rd /s /q "%DIST_DIR%\run_server.dist"
)
if exist "%DIST_DIR%\%BUILD_NAME%" (
    rd /s /q "%DIST_DIR%\%BUILD_NAME%"
)
if exist "%PROJECT_DIR%run_server.build" (
    rd /s /q "%PROJECT_DIR%run_server.build"
)

:: ── Nuitka compile ───────────────────────────────────────
echo Compiling with Nuitka (this takes several minutes)...
echo.

python -m nuitka ^
    --standalone ^
    --follow-imports ^
    --include-package=uvicorn ^
    --include-package=uvicorn.loops ^
    --include-package=uvicorn.protocols ^
    --include-package=uvicorn.lifespan ^
    --include-package=uvicorn.middleware ^
    --include-package=starlette ^
    --include-package=fastapi ^
    --include-package=pydantic ^
    --include-package=pydantic_core ^
    --include-package=annotated_types ^
    --include-package=slowapi ^
    --include-package=limits ^
    --include-package=apscheduler ^
    --include-package=bcrypt ^
    --include-package=dotenv ^
    --include-package=anyio ^
    --include-package=anyio._backends ^
    --include-package=h11 ^
    --include-package=click ^
    --include-package=argus ^
    --include-data-dir=static=static ^
    --windows-console-mode=force ^
    --output-filename=%BUILD_NAME% ^
    --output-dir=%DIST_DIR% ^
    run_server.py

if errorlevel 1 (
    echo.
    echo [ERROR] Nuitka build FAILED. Check output above.
    pause & exit /b 1
)

:: ── Rename dist folder to a clean name ───────────────────
echo.
echo Renaming output folder...
rename "%DIST_DIR%\run_server.dist" "%BUILD_NAME%"
if errorlevel 1 (
    echo [WARN] Could not rename dist folder — it may already be named correctly.
)

:: ── Clean up build temp and Nuitka cache ─────────────────
if exist "%LOCAL_TEMP%" rd /s /q "%LOCAL_TEMP%"
if exist "%PROJECT_DIR%run_server.build" (
    rd /s /q "%PROJECT_DIR%run_server.build"
)

:: ── Summary ───────────────────────────────────────────────
echo.
echo  =============================================
echo  BUILD COMPLETE
echo  =============================================
echo  Executable : %DIST_DIR%\%BUILD_NAME%\%BUILD_NAME%.exe
echo  Static dir : %DIST_DIR%\%BUILD_NAME%\static\
echo.
echo  DEPLOYMENT CHECKLIST:
echo    1. Copy dist\%BUILD_NAME%\ to the server (e.g. Q:\METAL\tools\ARGUS_server\)
echo    2. Place your .env file next to %BUILD_NAME%.exe
echo    3. Update start_argus.bat: set ARGUS_EXE to the new path
echo    4. Set Windows ACL on the deploy folder (deny Write for Domain Users)
echo  =============================================
echo.
pause
