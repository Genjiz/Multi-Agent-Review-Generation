@echo off
setlocal

cd /d "%~dp0.."

rem 优先使用 PATH 中的 Conda；未初始化 Shell 时回退到本机 Miniconda 安装路径。
set "CONDA_EXE="
for /f "delims=" %%I in ('where conda 2^>nul') do if not defined CONDA_EXE set "CONDA_EXE=%%I"
if not defined CONDA_EXE if exist "C:\ProgramData\miniconda3\Scripts\conda.exe" set "CONDA_EXE=C:\ProgramData\miniconda3\Scripts\conda.exe"

if not defined CONDA_EXE (
    echo [ERROR] Conda executable not found. Expected conda in PATH or C:\ProgramData\miniconda3\Scripts\conda.exe.
    exit /b 1
)

"%CONDA_EXE%" run -n AutoReview python scripts/run_workbench_api.py --host 127.0.0.1 --port 8000 --reload
