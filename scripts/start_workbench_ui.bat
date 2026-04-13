@echo off
setlocal

cd /d "%~dp0.."

if not exist "workbench_ui\node_modules" (
    call npm --prefix workbench_ui install
)

call npm --prefix workbench_ui run dev -- --host 127.0.0.1 --port 5173
