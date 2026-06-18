from pathlib import Path

THU_MUC_GOC = Path(__file__).resolve().parent

THU_MUC_DU_LIEU = THU_MUC_GOC / "data" / "faces"
THU_MUC_ONNX = THU_MUC_GOC / "models" / "onnx"
THU_MUC_DATABASE = THU_MUC_GOC / "models" / "database"
THU_MUC_DIEM_DANH = THU_MUC_GOC / "attendance"
THU_MUC_XUAT = THU_MUC_GOC / "exports"
THU_MUC_LOG = THU_MUC_GOC / "logs"
THU_MUC_WEB_DATA = THU_MUC_GOC / "data" / "web"

FILE_MO_HINH_PHAT_HIEN = THU_MUC_ONNX / "face_detection_yunet_2023mar.onnx"
FILE_MO_HINH_NHAN_DIEN = THU_MUC_ONNX / "face_recognition_sface_2021dec.onnx"
FILE_DATABASE = THU_MUC_DATABASE / "face_database.npz"

FILE_PHIEN_HOC = THU_MUC_WEB_DATA / "sessions.json"
FILE_DANH_SACH_SINH_VIEN = THU_MUC_WEB_DATA / "students.csv"

DEFAULT_THRESHOLD = 0.50
DEFAULT_MARGIN = 0.06

MIN_FACE_SIZE = 70
MIN_BRIGHTNESS = 30
MAX_BRIGHTNESS = 235
MIN_BLUR_SCORE = 20

SECRET_KEY = "nhom2_web_diem_danh_theo_repo_github"
