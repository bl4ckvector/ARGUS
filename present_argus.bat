@echo off
setlocal
title Argus Mockup Presentation

:: ---------------------------------------------------------------------------
:: Quick launch for an ARGUS CLIENT MOCKUP / DEMO.
::
:: Brings up a LOCAL Argus server (port 8002) against a curated demo dataset
:: and opens it in the browser. Presentation only: Discord DMs and the live
:: ZFX Directory sync are disabled, and the database points at the demo copy --
:: it never touches the live Q:\METAL\data\argus database or real staff.
::
:: Log in as "saad.m" (TD role, no password) to see every tab.
:: ---------------------------------------------------------------------------

cd /d "%~dp0"
set "ARGUS_DIR=%~dp0"
set "LOG_DIR=%ARGUS_DIR%logs"
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

set "DEMO_URL=http://localhost:8002"

echo Checking for a running demo server at %DEMO_URL% ...
curl -s -o nul "%DEMO_URL%/api/config"
if not errorlevel 1 (
    echo Demo server already running - reusing it.
    goto open
)

echo Starting local Argus demo server ...
start "Argus Demo Server" /min cmd /c python "%ARGUS_DIR%present_server.py" ^> "%LOG_DIR%\demo_server.log" 2^>^&1

echo Waiting for the server to come up ...
set /a _tries=0
:waitloop
curl -s -o nul "%DEMO_URL%/api/config"
if not errorlevel 1 goto open
set /a _tries+=1
if %_tries% geq 60 (
    echo.
    echo Server did not respond after ~60s. See "%LOG_DIR%\demo_server.log".
    pause
    exit /b 1
)
ping -n 2 127.0.0.1 >nul
goto waitloop

:open
echo.
echo   Argus mockup: %DEMO_URL%/
echo   Log in as:    saad.m   (TD / admin - sees everything, no password)
echo.
start "" "%DEMO_URL%/"

endlocal
