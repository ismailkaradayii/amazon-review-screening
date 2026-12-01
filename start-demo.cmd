@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.13 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip --disable-pip-version-check install -q -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m streamlit run app.py --server.headless=false
if errorlevel 1 goto failed
exit /b 0

:failed
echo The demo could not start. Check the error above and the setup instructions in README.md.
pause
exit /b 1
