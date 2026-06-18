import base64
import csv
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from web_config import (
    THU_MUC_DU_LIEU,
    THU_MUC_ONNX,
    THU_MUC_DATABASE,
    THU_MUC_DIEM_DANH,
    THU_MUC_XUAT,
    THU_MUC_LOG,
    THU_MUC_WEB_DATA,
    FILE_PHIEN_HOC,
    FILE_DANH_SACH_SINH_VIEN,
)

ATTENDANCE_HEADER = [
    "thoi_gian",
    "phien_id",
    "mon_hoc",
    "lop",
    "ma_sinh_vien_nhap",
    "ma_sinh_vien_nhan_dien",
    "ho_ten",
    "loai_kiem_tra",
    "ket_qua",
    "do_tin_cay",
    "challenge",
    "ghi_chu",
]

def tao_thu_muc_can_thiet() -> None:
    for thu_muc in [
        THU_MUC_DU_LIEU,
        THU_MUC_ONNX,
        THU_MUC_DATABASE,
        THU_MUC_DIEM_DANH,
        THU_MUC_XUAT,
        THU_MUC_LOG,
        THU_MUC_WEB_DATA,
    ]:
        thu_muc.mkdir(parents=True, exist_ok=True)

def thoi_gian_hien_tai() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def thoi_gian_file() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def ten_an_toan(text: str) -> str:
    text = str(text).strip()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^a-zA-Z0-9_\\-À-ỹ]", "", text)
    return text[:80] if text else "khong_ten"

def doc_json(path: Path, mac_dinh: Any) -> Any:
    if not path.exists():
        return mac_dinh
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return mac_dinh

def ghi_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def doc_phien_hoc() -> Dict[str, Dict[str, Any]]:
    return doc_json(FILE_PHIEN_HOC, {})

def ghi_phien_hoc(phien_hoc: Dict[str, Dict[str, Any]]) -> None:
    ghi_json(FILE_PHIEN_HOC, phien_hoc)

def giai_ma_anh_base64(data_url: str) -> Optional[bytes]:
    if not data_url:
        return None
    try:
        if "," in data_url:
            data_url = data_url.split(",", 1)[1]
        return base64.b64decode(data_url)
    except Exception:
        return None

def duong_dan_csv_diem_danh(phien_id: str) -> Path:
    return THU_MUC_DIEM_DANH / f"{phien_id}_diem_danh.csv"

def duong_dan_csv_tong_ket(phien_id: str) -> Path:
    return THU_MUC_XUAT / f"{phien_id}_tong_ket.csv"

def ghi_dong_diem_danh(phien_id: str, row: Dict[str, Any]) -> None:
    path = duong_dan_csv_diem_danh(phien_id)
    file_exists = path.exists()

    with path.open("a", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=ATTENDANCE_HEADER)
        if not file_exists:
            writer.writeheader()
        writer.writerow({key: row.get(key, "") for key in ATTENDANCE_HEADER})

def doc_diem_danh(phien_id: str) -> List[Dict[str, str]]:
    path = duong_dan_csv_diem_danh(phien_id)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

def da_diem_danh_dau_gio(phien_id: str, ma_sinh_vien: str) -> bool:
    rows = doc_diem_danh(phien_id)
    ma_sinh_vien = ma_sinh_vien.strip().upper()

    for row in rows:
        same_student = row.get("ma_sinh_vien_nhap", "").strip().upper() == ma_sinh_vien
        first_check = row.get("loai_kiem_tra", "") == "dau_gio"
        accepted = row.get("ket_qua", "") in ["Có mặt", "Đi muộn"]
        if same_student and first_check and accepted:
            return True
    return False

def tao_file_sinh_vien_mau() -> None:
    if FILE_DANH_SACH_SINH_VIEN.exists():
        return

    rows = [
        {"ma_sinh_vien": "SV001", "ho_ten": "Nguyen Van A", "lop": "DHKL18A2"},
        {"ma_sinh_vien": "SV002", "ho_ten": "Tran Thi B", "lop": "DHKL18A2"},
        {"ma_sinh_vien": "SV003", "ho_ten": "Le Van C", "lop": "DHKL18A2"},
    ]

    with FILE_DANH_SACH_SINH_VIEN.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["ma_sinh_vien", "ho_ten", "lop"])
        writer.writeheader()
        writer.writerows(rows)

def doc_danh_sach_sinh_vien() -> Dict[str, Dict[str, str]]:
    students = {}
    if not FILE_DANH_SACH_SINH_VIEN.exists():
        return students

    with FILE_DANH_SACH_SINH_VIEN.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            ma = row.get("ma_sinh_vien", "").strip().upper()
            if ma:
                students[ma] = {
                    "ma_sinh_vien": ma,
                    "ho_ten": row.get("ho_ten", "").strip(),
                    "lop": row.get("lop", "").strip(),
                }
    return students

def tao_csv_tong_ket(phien_id: str, session_info: Dict[str, Any], students: Dict[str, Dict[str, str]]) -> Path:
    rows = doc_diem_danh(phien_id)
    path = duong_dan_csv_tong_ket(phien_id)
    by_student: Dict[str, Dict[str, Any]] = {}

    for row in rows:
        ma = row.get("ma_sinh_vien_nhap", "").strip().upper()
        if not ma:
            continue

        if ma not in by_student:
            by_student[ma] = {
                "ma_sinh_vien": ma,
                "ho_ten": row.get("ho_ten", ""),
                "lop": row.get("lop", session_info.get("lop", "")),
                "diem_danh_dau_gio": "Chưa điểm danh",
                "so_lan_dang_hoc": 0,
                "so_lan_canh_bao": 0,
                "tong_lan_kiem_tra": 0,
                "ghi_chu": "",
            }

        loai = row.get("loai_kiem_tra", "")
        ket_qua = row.get("ket_qua", "")

        if loai == "dau_gio":
            if ket_qua in ["Có mặt", "Đi muộn"]:
                by_student[ma]["diem_danh_dau_gio"] = ket_qua
            elif by_student[ma]["diem_danh_dau_gio"] == "Chưa điểm danh":
                by_student[ma]["diem_danh_dau_gio"] = ket_qua

        if loai == "dinh_ky":
            by_student[ma]["tong_lan_kiem_tra"] += 1
            if ket_qua == "Đang học":
                by_student[ma]["so_lan_dang_hoc"] += 1
            elif ket_qua:
                by_student[ma]["so_lan_canh_bao"] += 1

    target_class = str(session_info.get("lop", "")).strip().upper()
    for ma, info in students.items():
        same_class = not target_class or info.get("lop", "").strip().upper() == target_class
        if same_class and ma not in by_student:
            by_student[ma] = {
                "ma_sinh_vien": ma,
                "ho_ten": info.get("ho_ten", ""),
                "lop": info.get("lop", ""),
                "diem_danh_dau_gio": "Vắng",
                "so_lan_dang_hoc": 0,
                "so_lan_canh_bao": 0,
                "tong_lan_kiem_tra": 0,
                "ghi_chu": "Không có dữ liệu điểm danh",
            }

    header = [
        "ma_sinh_vien",
        "ho_ten",
        "lop",
        "diem_danh_dau_gio",
        "so_lan_dang_hoc",
        "so_lan_canh_bao",
        "tong_lan_kiem_tra",
        "ti_le_hien_dien_dinh_ky",
        "ket_luan",
        "ghi_chu",
    ]

    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=header)
        writer.writeheader()

        for ma in sorted(by_student):
            item = by_student[ma]
            total = int(item["tong_lan_kiem_tra"])
            present = int(item["so_lan_dang_hoc"])
            rate = round((present / total) * 100, 2) if total else ""

            dau_gio = item["diem_danh_dau_gio"]
            if dau_gio in ["Có mặt", "Đi muộn"]:
                if total == 0:
                    ket_luan = "Đã điểm danh"
                elif present >= max(1, int(total * 0.5)):
                    ket_luan = "Đạt"
                else:
                    ket_luan = "Cần xem lại"
            elif dau_gio == "Vắng":
                ket_luan = "Vắng"
            else:
                ket_luan = "Cần xem lại"

            out = dict(item)
            out["ti_le_hien_dien_dinh_ky"] = rate
            out["ket_luan"] = ket_luan
            writer.writerow(out)

    return path
