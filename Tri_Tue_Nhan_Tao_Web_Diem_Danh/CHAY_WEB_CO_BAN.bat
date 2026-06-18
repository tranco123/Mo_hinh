@echo off
title WEB DIEM DANH ONLINE - NHOM 2 - BAN CO BAN
echo ==================================================
echo  WEB DIEM DANH ONLINE - BAN CO BAN IT LOI NHAT
echo ==================================================
echo.
echo Ban nay chi cai Flask de mo web, tao link, mo camera va ghi CSV.
echo Phan nhan dien that se bao "chua san sang" neu chua cai NumPy/OpenCV/model/database.
echo.

python --version
if errorlevel 1 (
    echo Khong tim thay Python. Hay cai Python truoc.
    pause
    exit /b
)

echo.
echo [1] Nang cap pip...
python -m pip install --upgrade pip

echo.
echo [2] Cai Flask...
python -m pip install -r requirements_web_basic.txt

echo.
echo [3] Chay web...
echo Mo trinh duyet: http://127.0.0.1:5000
echo.
python app_web.py

pause
