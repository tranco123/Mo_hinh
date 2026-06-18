@echo off
title TAI MODEL VA TAO DATABASE
echo ==================================================
echo  TAI MODEL VA TAO DATABASE KHUON MAT
echo ==================================================
echo.

echo [1] Cai thu vien day du...
python -m pip install -r requirements_web_full.txt

echo.
echo [2] Tai model neu repo co download_models.py...
if exist download_models.py (
    python download_models.py
) else (
    echo Khong thay download_models.py. Ban hay copy file nay tu repo cu hoac tai model bang cach khac.
)

echo.
echo [3] Tao database tu anh trong data\faces...
if exist src\build_database.py (
    python src\build_database.py
) else (
    python build_database_web.py
)

echo.
echo Hoan tat. Kiem tra file:
echo models\database\face_database.npz
pause
