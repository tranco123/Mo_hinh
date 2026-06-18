from pathlib import Path

from web_config import (
    THU_MUC_DU_LIEU,
    THU_MUC_ONNX,
    THU_MUC_DATABASE,
    FILE_MO_HINH_PHAT_HIEN,
    FILE_MO_HINH_NHAN_DIEN,
    FILE_DATABASE,
)

DINH_DANG_ANH = ["*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp"]

def normalize_vector(np, vector):
    vector = np.asarray(vector, dtype=np.float32).reshape(-1)
    norm = np.linalg.norm(vector)
    if norm == 0:
        return vector
    return vector / norm

def tao_detector(cv2):
    if hasattr(cv2, "FaceDetectorYN"):
        return cv2.FaceDetectorYN.create(str(FILE_MO_HINH_PHAT_HIEN), "", (320, 320), 0.85, 0.30, 5000)
    return cv2.FaceDetectorYN_create(str(FILE_MO_HINH_PHAT_HIEN), "", (320, 320), 0.85, 0.30, 5000)

def tao_recognizer(cv2):
    if hasattr(cv2, "FaceRecognizerSF"):
        return cv2.FaceRecognizerSF.create(str(FILE_MO_HINH_NHAN_DIEN), "")
    return cv2.FaceRecognizerSF_create(str(FILE_MO_HINH_NHAN_DIEN), "")

def lay_danh_sach_anh(thu_muc_nguoi: Path):
    danh_sach = []
    for dinh_dang in DINH_DANG_ANH:
        danh_sach.extend(thu_muc_nguoi.glob(dinh_dang))
    danh_sach.sort()
    return danh_sach

def main():
    try:
        import cv2
        import numpy as np
    except Exception:
        print("Thiếu thư viện. Hãy chạy: python -m pip install -r requirements_web_full.txt")
        return

    THU_MUC_DU_LIEU.mkdir(parents=True, exist_ok=True)
    THU_MUC_ONNX.mkdir(parents=True, exist_ok=True)
    THU_MUC_DATABASE.mkdir(parents=True, exist_ok=True)

    if not FILE_MO_HINH_PHAT_HIEN.exists():
        print(f"Thiếu model YuNet: {FILE_MO_HINH_PHAT_HIEN}")
        print("Hãy chạy: python download_models.py")
        return

    if not FILE_MO_HINH_NHAN_DIEN.exists():
        print(f"Thiếu model SFace: {FILE_MO_HINH_NHAN_DIEN}")
        print("Hãy chạy: python download_models.py")
        return

    detector = tao_detector(cv2)
    recognizer = tao_recognizer(cv2)

    folders = [p for p in THU_MUC_DU_LIEU.iterdir() if p.is_dir()]
    folders.sort()

    if not folders:
        print(f"Chưa có ảnh trong: {THU_MUC_DU_LIEU}")
        print("Hãy tạo thư mục theo mã sinh viên, ví dụ:")
        print("data/faces/24174600072/1.jpg")
        return

    danh_sach_ten = []
    danh_sach_vector = []
    danh_sach_ten_mau = []

    print("Bắt đầu tạo database khuôn mặt...")
    for folder in folders:
        ma_sinh_vien = folder.name.strip().upper()
        images = lay_danh_sach_anh(folder)
        ok_count = 0

        if not images:
            print(f"Bỏ qua {ma_sinh_vien}: không có ảnh.")
            continue

        for image_path in images:
            image = cv2.imread(str(image_path))
            if image is None:
                print(f"Không đọc được ảnh: {image_path}")
                continue

            height, width = image.shape[:2]
            detector.setInputSize((width, height))
            _, faces = detector.detect(image)

            if faces is None or len(faces) == 0:
                print(f"Không thấy mặt: {image_path.name}")
                continue

            if len(faces) > 1:
                print(f"Nhiều hơn 1 mặt, bỏ qua: {image_path.name}")
                continue

            face = faces[0]
            try:
                aligned = recognizer.alignCrop(image, face)
                feature = recognizer.feature(aligned)
                feature = normalize_vector(np, feature)
            except Exception as exc:
                print(f"Lỗi trích xuất {image_path.name}: {exc}")
                continue

            danh_sach_ten.append(ma_sinh_vien)
            danh_sach_vector.append(feature)
            danh_sach_ten_mau.append(image_path.name)
            ok_count += 1

        print(f"{ma_sinh_vien}: {ok_count}/{len(images)} ảnh hợp lệ")

    if not danh_sach_vector:
        print("Không tạo được database vì không có ảnh hợp lệ.")
        return

    np.savez_compressed(
        FILE_DATABASE,
        ten=np.array(danh_sach_ten, dtype=object),
        vector=np.array(danh_sach_vector, dtype=np.float32),
        ten_mau=np.array(danh_sach_ten_mau, dtype=object),
    )

    print("\nHoàn tất.")
    print(f"Đã lưu database tại: {FILE_DATABASE}")
    print(f"Tổng số vector khuôn mặt: {len(danh_sach_vector)}")

if __name__ == "__main__":
    main()
