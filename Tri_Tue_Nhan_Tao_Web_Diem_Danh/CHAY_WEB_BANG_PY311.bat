@echo off
title WEB DIEM DANH ONLINE - PYTHON 3.11
echo ==================================================
echo  CHAY WEB BANG PYTHON 3.11 NEU MAY CO CAI
echo ==================================================
echo.
py -3.11 --version
if errorlevel 1 (
    echo May chua co Python 3.11 hoac py launcher khong nhan ra Python 3.11.
    pause
    exit /b
)

py -3.11 -m pip install --upgrade pip
py -3.11 -m pip install -r requirements_web_full.txt
py -3.11 app_web.py

pause
