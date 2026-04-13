@echo off
setlocal

cd /d "%~dp0.."
conda run -n mac_auto_review python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload
