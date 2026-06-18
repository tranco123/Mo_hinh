@echo off
title WEB DIEM DANH ONLINE - NHOM 2 - NHAN DIEN DAY DU
echo ==================================================
echo  WEB DIEM DANH ONLINE - BAN NHAN DIEN DAY DU
echo ==================================================
echo.
echo Ban nay cai Flask + NumPy + OpenCV contrib de nhan dien that.
echo Neu Python 3.13 cai NumPy/OpenCV loi, nen cai Python 3.11 hoac 3.12.
echo.

python --version

echo.
echo [1] Nang cap pip...
python -m pip install --upgrade pip

echo.
echo [2] Cai thu vien day du...
python -m pip install -r requirements_web_full.txt

echo.
echo [3] Neu chua co model, chay download_models.py cua repo cu.
echo File can co:
echo models\onnx\face_detection_yunet_2023mar.onnx
echo models\onnx\face_recognition_sface_2021dec.onnx
echo models\database\face_database.npz
echo.

echo [4] Chay web...
python app_web.py

pause
