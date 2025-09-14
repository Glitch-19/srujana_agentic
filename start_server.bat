@echo off
SETLOCAL
IF EXIST myenv\Scripts\activate.bat (
  CALL myenv\Scripts\activate.bat
) ELSE (
  echo Virtual environment not found. Create one and install requirements.
  EXIT /B 1
)
python run_server.py
ENDLOCAL
