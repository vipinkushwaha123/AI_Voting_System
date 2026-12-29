@echo off
cd /d "%~dp0"
py -m venv .venv || goto :error
.venv\Scripts\python -m pip install --upgrade pip || goto :error
.venv\Scripts\python -m pip install -r requirements.txt || goto :error
.venv\Scripts\python init_db.py || goto :error
.venv\Scripts\python create_admin.py
echo.
echo Setup complete. Open the folder in VS Code and press F5.
pause
exit /b 0
:error
echo Setup failed. Check the error above.
pause
exit /b 1
