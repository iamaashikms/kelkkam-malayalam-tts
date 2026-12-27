@echo off
rem Starts the app on Windows: double-click this file. Close the window or press Control-C to stop.
rem   start.bat --no-browser    does not open the page by itself
rem   start.bat --setup         repairs or updates everything first
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if "%~1"=="--setup" goto setup
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "models\.ready" goto setup
goto run

:setup
for %%v in (3.12 3.13 3.11 3.14) do (
  py -%%v -c "" >nul 2>&1 && (
    py -%%v scripts\setup.py --no-dev || goto failed
    goto ready
  )
)
python -c "import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 14))" >nul 2>&1 || goto nopython
python scripts\setup.py --no-dev || goto failed

:ready
if "%~1"=="--setup" shift

:run
".venv\Scripts\python.exe" -m app %1 || goto failed
exit /b 0

:nopython
echo Python is missing. Install it with this command, then open start.bat again:
echo   winget install Python.Python.3.12

:failed
echo The app stopped with an error.
pause
exit /b 1
