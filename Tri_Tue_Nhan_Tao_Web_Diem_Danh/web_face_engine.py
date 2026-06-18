from typing import Any, Dict, List, Optional


class WebFaceEngine:
    """
    Engine nhận diện khuôn mặt cho web.
    Thiết kế an toàn:
    - Không import cv2/numpy ở đầu file.
    - Nếu thiếu thư viện/model/database thì web vẫn chạy.
    - Hỗ trợ database của repo cũ: key ten, vector, ten_mau.
    """

    def __init__(self, threshold: float = 0.50, margin: float = 0.06):
        self.threshold = float(threshold)
        self.margin = float(margin)
        self.ready = False
        self.errors: List[str] = []
        self.cv2 = None
        self.np = None
        self.detector = None
        self.recognizer = None
        self.embeddings = None
        self.student_ids: List[str] = []
        self.student_names: List[str] = []
        self.load_engine()

    def load_engine(self) -> None:
        from web_config import FILE_MO_HINH_PHAT_HIEN, FILE_MO_HINH_NHAN_DIEN, FILE_DATABASE

        self.ready = False
        self.errors = []

        try:
            import cv2
            self.cv2 = cv2
        except Exception:
            self.errors.append("Chưa cài OpenCV. Chạy: python -m pip install opencv-contrib-python")
            return

        try:
            import numpy as np
            self.np = np
        except Exception:
            self.errors.append("Chưa cài NumPy. Chạy: python -m pip install numpy")
            return

        if not FILE_MO_HINH_PHAT_HIEN.exists():
            self.errors.append(f"Thiếu model YuNet: {FILE_MO_HINH_PHAT_HIEN}")
            return

        if not FILE_MO_HINH_NHAN_DIEN.exists():
            self.errors.append(f"Thiếu model SFace: {FILE_MO_HINH_NHAN_DIEN}")
            return

        if not FILE_DATABASE.exists():
            self.errors.append(f"Thiếu database khuôn mặt: {FILE_DATABASE}")
            return

        try:
            if hasattr(self.cv2, "FaceDetectorYN"):
                self.detector = self.cv2.FaceDetectorYN.create(
                    str(FILE_MO_HINH_PHAT_HIEN),
                    "",
                    (320, 320),
                    0.85,
                    0.30,
                    5000,
                )
            else:
                self.detector = self.cv2.FaceDetectorYN_create(
                    str(FILE_MO_HINH_PHAT_HIEN),
                    "",
                    (320, 320),
                    0.85,
                    0.30,
                    5000,
                )
        except Exception as exc:
            self.errors.append(f"Không tạo được YuNet detector: {exc}")
            return

        try:
            if hasattr(self.cv2, "FaceRecognizerSF"):
                self.recognizer = self.cv2.FaceRecognizerSF.create(str(FILE_MO_HINH_NHAN_DIEN), "")
            else:
                self.recognizer = self.cv2.FaceRecognizerSF_create(str(FILE_MO_HINH_NHAN_DIEN), "")
        except Exception as exc:
            self.errors.append(f"Không tạo được SFace recognizer: {exc}")
            return

        try:
            self._load_database(FILE_DATABASE)
        except Exception as exc:
            self.errors.append(f"Không đọc được face_database.npz: {exc}")
            return

        self.ready = True

    def engine_status(self) -> Dict[str, Any]:
        return {
            "ready": self.ready,
            "errors": self.errors,
            "threshold": self.threshold,
            "margin": self.margin,
            "so_vector_trong_database": 0 if self.embeddings is None else int(self.embeddings.shape[0]),
            "so_sinh_vien": len(set(self.student_ids)),
        }

    def normalize_vector(self, vector):
        np = self.np
        vector = np.asarray(vector, dtype=np.float32).reshape(-1)
        norm = np.linalg.norm(vector)
        if norm == 0:
            return vector
        return vector / norm

    def _pick_key(self, npz_file: Any, candidates: List[str]) -> Optional[str]:
        available = set(npz_file.files)
        for key in candidates:
            if key in available:
                return key
        return None

    def _load_database(self, database_path) -> None:
        np = self.np
        data = np.load(database_path, allow_pickle=True)

        embedding_key = self._pick_key(
            data,
            ["vector", "embeddings", "features", "vectors", "face_embeddings"],
        )
        id_key = self._pick_key(
            data,
            ["ten", "ids", "labels", "student_ids", "ma_sinh_vien", "names"],
        )
        name_key = self._pick_key(
            data,
            ["ho_ten", "student_names", "full_names", "names", "ten"],
        )

        if embedding_key is None:
            raise ValueError(f"Không tìm thấy key vector/embeddings. Các key hiện có: {data.files}")

        if id_key is None:
            raise ValueError(f"Không tìm thấy key ten/ids/labels. Các key hiện có: {data.files}")

        embeddings = np.asarray(data[embedding_key], dtype=np.float32)
        if embeddings.ndim != 2:
            raise ValueError("Vector trong database phải là mảng 2 chiều.")

        ids = [str(x).strip().upper() for x in list(data[id_key])]
        if len(ids) != embeddings.shape[0]:
            raise ValueError("Số lượng tên/id không khớp số lượng vector.")

        if name_key is not None:
            names = [str(x).strip() for x in list(data[name_key])]
            if len(names) != len(ids):
                names = ids
        else:
            names = ids

        self.embeddings = np.vstack([self.normalize_vector(vec) for vec in embeddings])
        self.student_ids = ids
        self.student_names = names

    def decode_image_from_bytes(self, image_bytes):
        np = self.np
        cv2 = self.cv2
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    def image_quality_note(self, image) -> str:
        from web_config import MIN_BRIGHTNESS, MAX_BRIGHTNESS, MIN_BLUR_SCORE

        cv2 = self.cv2
        np = self.np
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        brightness = float(np.mean(gray))
        blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

        notes = []
        if brightness < MIN_BRIGHTNESS:
            notes.append("Ảnh quá tối")
        if brightness > MAX_BRIGHTNESS:
            notes.append("Ảnh quá sáng")
        if blur_score < MIN_BLUR_SCORE:
            notes.append("Ảnh hơi mờ")

        return "; ".join(notes)

    def _best_match(self, feature):
        np = self.np
        sims = self.embeddings @ feature
        order = np.argsort(sims)[::-1]
        best_index = int(order[0])
        best_score = float(sims[best_index])

        second_score = 0.0
        if len(order) >= 2:
            second_score = float(sims[int(order[1])])

        return best_index, best_score, second_score

    def recognize_bytes(self, image_bytes: bytes) -> Dict[str, Any]:
        from web_config import MIN_FACE_SIZE

        if not self.ready:
            return {
                "ok": False,
                "ket_qua": "Chưa sẵn sàng nhận diện",
                "ghi_chu": " | ".join(self.errors),
                "so_khuon_mat": 0,
            }

        if not image_bytes:
            return {
                "ok": False,
                "ket_qua": "Lỗi ảnh",
                "ghi_chu": "Không nhận được ảnh từ trình duyệt",
                "so_khuon_mat": 0,
            }

        try:
            image = self.decode_image_from_bytes(image_bytes)
        except Exception as exc:
            return {
                "ok": False,
                "ket_qua": "Lỗi đọc ảnh",
                "ghi_chu": str(exc),
                "so_khuon_mat": 0,
            }

        if image is None:
            return {
                "ok": False,
                "ket_qua": "Lỗi ảnh",
                "ghi_chu": "Ảnh gửi lên không hợp lệ",
                "so_khuon_mat": 0,
            }

        cv2 = self.cv2

        height, width = image.shape[:2]
        self.detector.setInputSize((width, height))
        _, faces = self.detector.detect(image)

        if faces is None or len(faces) == 0:
            return {
                "ok": False,
                "ket_qua": "Không phát hiện khuôn mặt",
                "ghi_chu": "Vui lòng nhìn thẳng, đủ sáng, không che mặt",
                "so_khuon_mat": 0,
            }

        if len(faces) > 1:
            return {
                "ok": False,
                "ket_qua": "Nghi vấn nhiều khuôn mặt",
                "ghi_chu": "Chỉ cho phép một khuôn mặt trong khung hình để chống điểm danh hộ",
                "so_khuon_mat": int(len(faces)),
            }

        face = faces[0]
        x, y, w, h = face[:4]
        if min(w, h) < MIN_FACE_SIZE:
            return {
                "ok": False,
                "ket_qua": "Khuôn mặt quá nhỏ",
                "ghi_chu": "Vui lòng đưa mặt gần camera hơn",
                "so_khuon_mat": 1,
            }

        try:
            aligned = self.recognizer.alignCrop(image, face)
            feature = self.recognizer.feature(aligned)
            feature = self.normalize_vector(feature)
        except Exception as exc:
            return {
                "ok": False,
                "ket_qua": "Lỗi trích xuất đặc trưng",
                "ghi_chu": str(exc),
                "so_khuon_mat": 1,
            }

        best_index, best_score, second_score = self._best_match(feature)
        margin_score = best_score - second_score

        recognized_id = self.student_ids[best_index]
        recognized_name = self.student_names[best_index]

        if best_score < self.threshold:
            return {
                "ok": False,
                "ket_qua": "Không khớp database",
                "ma_sinh_vien_nhan_dien": recognized_id,
                "ho_ten": recognized_name,
                "do_tin_cay": round(best_score * 100, 2),
                "ghi_chu": f"Độ tin cậy thấp hơn ngưỡng {self.threshold}",
                "so_khuon_mat": 1,
            }

        if margin_score < self.margin:
            return {
                "ok": False,
                "ket_qua": "Nghi vấn giống người khác",
                "ma_sinh_vien_nhan_dien": recognized_id,
                "ho_ten": recognized_name,
                "do_tin_cay": round(best_score * 100, 2),
                "ghi_chu": f"Margin {round(margin_score, 4)} thấp hơn {self.margin}, có nguy cơ nhận nhầm",
                "so_khuon_mat": 1,
            }

        quality_note = self.image_quality_note(image)
        note = "Nhận diện thành công"
        if quality_note:
            note += "; " + quality_note

        return {
            "ok": True,
            "ket_qua": "Nhận diện thành công",
            "ma_sinh_vien_nhan_dien": recognized_id,
            "ho_ten": recognized_name,
            "do_tin_cay": round(best_score * 100, 2),
            "ghi_chu": note,
            "so_khuon_mat": 1,
        }
