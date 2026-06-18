from datetime import datetime, timedelta
from uuid import uuid4
import random

from flask import Flask, jsonify, redirect, render_template, request, send_file, url_for

from web_config import SECRET_KEY, DEFAULT_THRESHOLD, DEFAULT_MARGIN
from web_face_engine import WebFaceEngine
from web_utils import (
    tao_thu_muc_can_thiet,
    tao_file_sinh_vien_mau,
    doc_phien_hoc,
    ghi_phien_hoc,
    thoi_gian_hien_tai,
    thoi_gian_file,
    ten_an_toan,
    giai_ma_anh_base64,
    ghi_dong_diem_danh,
    doc_diem_danh,
    da_diem_danh_dau_gio,
    doc_danh_sach_sinh_vien,
    tao_csv_tong_ket,
    duong_dan_csv_diem_danh,
)

tao_thu_muc_can_thiet()
tao_file_sinh_vien_mau()

app = Flask(
    __name__,
    template_folder="web/templates",
    static_folder="web/static",
)
app.secret_key = SECRET_KEY

face_engine = WebFaceEngine(threshold=DEFAULT_THRESHOLD, margin=DEFAULT_MARGIN)

CHALLENGES = [
    "Nhìn thẳng vào camera",
    "Quay mặt nhẹ sang trái",
    "Quay mặt nhẹ sang phải",
    "Chớp mắt rồi bấm xác nhận",
]

def parse_datetime(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

def lay_phien_hoc(phien_id: str):
    sessions = doc_phien_hoc()
    return sessions.get(phien_id)

def trang_thai_phien_hoc(session_info):
    start_time = parse_datetime(session_info["start_time"])
    duration_minutes = int(session_info.get("duration_minutes", 45))
    checkin_minutes = int(session_info.get("checkin_minutes", 10))

    now = datetime.now()
    checkin_deadline = start_time + timedelta(minutes=checkin_minutes)
    end_time = start_time + timedelta(minutes=duration_minutes)

    if now < start_time:
        return "Chưa đến giờ", checkin_deadline, end_time
    if now <= checkin_deadline:
        return "Đang mở điểm danh đầu giờ", checkin_deadline, end_time
    if now <= end_time:
        return "Đã quá thời gian điểm danh đầu giờ", checkin_deadline, end_time
    return "Đã kết thúc phiên học", checkin_deadline, end_time

@app.route("/")
def home():
    sessions = doc_phien_hoc()
    engine_status = face_engine.engine_status()
    sorted_sessions = sorted(
        sessions.items(),
        key=lambda item: item[1].get("created_at", ""),
        reverse=True,
    )
    return render_template(
        "teacher_home.html",
        sessions=sorted_sessions,
        engine_status=engine_status,
    )

@app.route("/reload-engine", methods=["POST"])
def reload_engine():
    global face_engine
    face_engine = WebFaceEngine(threshold=DEFAULT_THRESHOLD, margin=DEFAULT_MARGIN)
    return redirect(url_for("home"))

@app.route("/create-session", methods=["POST"])
def create_session():
    mon_hoc = request.form.get("mon_hoc", "Nhập môn Trí tuệ nhân tạo").strip()
    lop = request.form.get("lop", "DHKL18A2").strip()

    try:
        duration_minutes = int(request.form.get("duration_minutes", 45))
    except Exception:
        duration_minutes = 45

    try:
        checkin_minutes = int(request.form.get("checkin_minutes", 10))
    except Exception:
        checkin_minutes = 10

    try:
        periodic_minutes = int(request.form.get("periodic_minutes", 25))
    except Exception:
        periodic_minutes = 25

    start_time_input = request.form.get("start_time", "").strip()
    if start_time_input:
        try:
            start_dt = datetime.strptime(start_time_input, "%Y-%m-%dT%H:%M")
        except Exception:
            start_dt = datetime.now()
    else:
        start_dt = datetime.now()

    phien_id = f"{ten_an_toan(lop)}_{ten_an_toan(mon_hoc)}_{thoi_gian_file()}_{uuid4().hex[:6]}"

    sessions = doc_phien_hoc()
    sessions[phien_id] = {
        "phien_id": phien_id,
        "mon_hoc": mon_hoc,
        "lop": lop,
        "duration_minutes": duration_minutes,
        "checkin_minutes": checkin_minutes,
        "periodic_minutes": periodic_minutes,
        "start_time": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "created_at": thoi_gian_hien_tai(),
        "is_open": True,
    }
    ghi_phien_hoc(sessions)

    return redirect(url_for("teacher_session", phien_id=phien_id))

@app.route("/teacher/<phien_id>")
def teacher_session(phien_id):
    session_info = lay_phien_hoc(phien_id)
    if session_info is None:
        return "Không tìm thấy phiên học", 404

    status, checkin_deadline, end_time = trang_thai_phien_hoc(session_info)
    rows = doc_diem_danh(phien_id)
    student_link = request.host_url.rstrip("/") + url_for("student_page", phien_id=phien_id)

    return render_template(
        "teacher_session.html",
        session_info=session_info,
        student_link=student_link,
        status=status,
        checkin_deadline=checkin_deadline.strftime("%Y-%m-%d %H:%M:%S"),
        end_time=end_time.strftime("%Y-%m-%d %H:%M:%S"),
        rows=rows[-100:],
        engine_status=face_engine.engine_status(),
    )

@app.route("/student/<phien_id>")
def student_page(phien_id):
    session_info = lay_phien_hoc(phien_id)
    if session_info is None:
        return "Không tìm thấy phiên học", 404

    status, checkin_deadline, end_time = trang_thai_phien_hoc(session_info)
    challenge = random.choice(CHALLENGES)

    return render_template(
        "student.html",
        session_info=session_info,
        status=status,
        checkin_deadline=checkin_deadline.strftime("%Y-%m-%d %H:%M:%S"),
        end_time=end_time.strftime("%Y-%m-%d %H:%M:%S"),
        challenge=challenge,
    )

@app.route("/api/verify/<phien_id>", methods=["POST"])
def api_verify(phien_id):
    session_info = lay_phien_hoc(phien_id)
    if session_info is None:
        return jsonify({"ok": False, "message": "Không tìm thấy phiên học"}), 404

    data = request.get_json(silent=True) or {}

    ma_sinh_vien_nhap = str(data.get("ma_sinh_vien", "")).strip().upper()
    image_data = data.get("image", "")
    loai_kiem_tra = str(data.get("loai_kiem_tra", "dau_gio")).strip()
    challenge = str(data.get("challenge", "")).strip()

    if not ma_sinh_vien_nhap:
        return jsonify({"ok": False, "message": "Vui lòng nhập mã sinh viên"})

    status, checkin_deadline, end_time = trang_thai_phien_hoc(session_info)
    now = datetime.now()

    if now > end_time:
        row = {
            "thoi_gian": thoi_gian_hien_tai(),
            "phien_id": phien_id,
            "mon_hoc": session_info.get("mon_hoc", ""),
            "lop": session_info.get("lop", ""),
            "ma_sinh_vien_nhap": ma_sinh_vien_nhap,
            "ma_sinh_vien_nhan_dien": "",
            "ho_ten": "",
            "loai_kiem_tra": loai_kiem_tra,
            "ket_qua": "Hết hạn điểm danh",
            "do_tin_cay": "",
            "challenge": challenge,
            "ghi_chu": "Phiên học đã kết thúc",
        }
        ghi_dong_diem_danh(phien_id, row)
        return jsonify({"ok": False, "message": "Phiên học đã kết thúc", "row": row})

    if loai_kiem_tra == "dau_gio" and da_diem_danh_dau_gio(phien_id, ma_sinh_vien_nhap):
        return jsonify({
            "ok": False,
            "message": "Sinh viên này đã điểm danh đầu giờ trong phiên học này, hệ thống không ghi trùng.",
        })

    image_bytes = giai_ma_anh_base64(image_data)
    result = face_engine.recognize_bytes(image_bytes)

    ma_sinh_vien_nhan_dien = str(result.get("ma_sinh_vien_nhan_dien", "")).strip().upper()
    ho_ten = str(result.get("ho_ten", ""))
    do_tin_cay = result.get("do_tin_cay", "")

    if not result.get("ok"):
        ket_qua = result.get("ket_qua", "Không hợp lệ")
        ghi_chu = result.get("ghi_chu", "")
    elif ma_sinh_vien_nhan_dien != ma_sinh_vien_nhap:
        ket_qua = "Sai người"
        ghi_chu = f"Mã nhập là {ma_sinh_vien_nhap}, nhưng khuôn mặt nhận diện là {ma_sinh_vien_nhan_dien}. Có thể điểm danh hộ."
    else:
        if loai_kiem_tra == "dinh_ky":
            ket_qua = "Đang học"
            ghi_chu = "Xác nhận định kỳ thành công"
        else:
            if now <= checkin_deadline:
                ket_qua = "Có mặt"
                ghi_chu = "Điểm danh trong thời gian cho phép"
            else:
                ket_qua = "Đi muộn"
                ghi_chu = "Điểm danh sau thời gian đầu giờ"

    row = {
        "thoi_gian": thoi_gian_hien_tai(),
        "phien_id": phien_id,
        "mon_hoc": session_info.get("mon_hoc", ""),
        "lop": session_info.get("lop", ""),
        "ma_sinh_vien_nhap": ma_sinh_vien_nhap,
        "ma_sinh_vien_nhan_dien": ma_sinh_vien_nhan_dien,
        "ho_ten": ho_ten,
        "loai_kiem_tra": loai_kiem_tra,
        "ket_qua": ket_qua,
        "do_tin_cay": do_tin_cay,
        "challenge": challenge,
        "ghi_chu": ghi_chu,
    }

    ghi_dong_diem_danh(phien_id, row)
    success_results = ["Có mặt", "Đi muộn", "Đang học"]

    return jsonify({
        "ok": ket_qua in success_results,
        "message": ket_qua,
        "row": row,
        "raw_result": result,
    })

@app.route("/download/attendance/<phien_id>")
def download_attendance(phien_id):
    path = duong_dan_csv_diem_danh(phien_id)
    if not path.exists():
        return "Chưa có file điểm danh", 404
    return send_file(path, as_attachment=True)

@app.route("/download/summary/<phien_id>")
def download_summary(phien_id):
    session_info = lay_phien_hoc(phien_id)
    if session_info is None:
        return "Không tìm thấy phiên học", 404

    students = doc_danh_sach_sinh_vien()
    path = tao_csv_tong_ket(phien_id, session_info, students)
    return send_file(path, as_attachment=True)

@app.route("/health")
def health():
    return jsonify({
        "app": "ok",
        "face_engine": face_engine.engine_status(),
    })

if __name__ == "__main__":
    print("=" * 60)
    print("WEB DIEM DANH ONLINE - NHOM 2")
    print("Mo trinh duyet: http://127.0.0.1:5000")
    print("Nhan Ctrl + C de dung server.")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
