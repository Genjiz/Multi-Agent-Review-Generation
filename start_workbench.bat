@echo off
setlocal

set "ROOT=%~dp0"
cd /d "%ROOT%"

where conda >nul 2>nul
if errorlevel 1 (
    echo [ERROR] conda command not found. Please install Anaconda or Miniconda and add conda to PATH.
    pause
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm command not found. Please install Node.js and add npm to PATH.
    pause
    exit /b 1
)

start "Workbench API" "%ComSpec%" /k call "%ROOT%scripts\start_workbench_api.bat"
start "Workbench UI" "%ComSpec%" /k call "%ROOT%scripts\start_workbench_ui.bat"

echo [INFO] Waiting for the workbench to become ready...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$deadline=(Get-Date).AddMinutes(2); while ((Get-Date) -lt $deadline) { try { Invoke-WebRequest -Uri 'http://127.0.0.1:5173/api/health' -UseBasicParsing -TimeoutSec 2 | Out-Null; exit 0 } catch { Start-Sleep -Seconds 2 } }; exit 1"
if errorlevel 1 (
    echo [ERROR] Workbench did not become ready within 2 minutes.
    echo [ERROR] Please check the Workbench API and Workbench UI windows for startup errors.
    pause
    exit /b 1
)

start "" "http://127.0.0.1:5173"
