@echo off
cd /d "%~dp0"
echo Starting Remote Device Manager agent...
echo Keep this window open (you can minimize it) - closing it stops remote control.
echo.
python main.py
pause
