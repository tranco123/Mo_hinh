# Web điểm danh online tích hợp theo repo Tri_Tue_Nhan_Tao

## Chạy bản cơ bản

```bash
python -m pip install -r requirements_web_basic.txt
python app_web.py
```

Hoặc bấm:

```text
CHAY_WEB_CO_BAN.bat
```

## Chạy bản nhận diện thật

```bash
python -m pip install -r requirements_web_full.txt
python download_models.py
python build_database_web.py
python app_web.py
```

Hoặc bấm:

```text
CHAY_TAI_MODEL_VA_TAO_DATABASE.bat
CHAY_WEB_NHAN_DIEN_DAY_DU.bat
```

## Đường dẫn đúng theo repo

```text
data/faces/
models/onnx/
models/database/face_database.npz
attendance/
exports/
```

## Tên thư mục ảnh

Nên đặt theo mã sinh viên:

```text
data/faces/24174600072/
```

Khi sinh viên nhập `24174600072`, hệ thống sẽ kiểm tra khuôn mặt có khớp thư mục/database đó không.
