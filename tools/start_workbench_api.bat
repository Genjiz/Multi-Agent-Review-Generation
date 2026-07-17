@echo off
cd /d "%~dp0.."
"C:\ProgramData\miniconda3\Scripts\conda.exe" run --no-capture-output -n AutoReview python -X utf8 -m tools.start_workbench_api
