@echo off
cd /d "%~dp0"
py -3.11 -m venv venv || goto :fail
venv\Scripts\python -m pip install --upgrade pip
venv\Scripts\python -m pip install -r requirements.txt || goto :fail
echo.
echo Setup finished. Now double-click run_app.bat
pause
exit /b 0
:fail
echo Setup failed. Install Python 3.11 from python.org and read the message above.
pause
exit /b 1
