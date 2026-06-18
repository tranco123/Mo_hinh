let stream = null;

async function startCamera() {
    const resultBox = document.getElementById("resultBox");
    const video = document.getElementById("video");

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        resultBox.innerHTML = "Trình duyệt không hỗ trợ mở camera. Hãy dùng Chrome hoặc Edge.";
        return;
    }

    try {
        stream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: "user",
                width: { ideal: 960 },
                height: { ideal: 720 }
            },
            audio: false
        });

        video.srcObject = stream;
        resultBox.innerHTML = "Camera đã mở. Hãy làm theo yêu cầu chống điểm danh hộ rồi bấm xác nhận.";
    } catch (error) {
        resultBox.innerHTML = "Không mở được camera. Hãy kiểm tra quyền camera trên trình duyệt.";
    }
}

function stopCamera() {
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
        stream = null;
    }

    const video = document.getElementById("video");
    video.srcObject = null;
    document.getElementById("resultBox").innerHTML = "Đã dừng camera.";
}

function captureImage() {
    const video = document.getElementById("video");
    const canvas = document.getElementById("canvas");

    if (!video.srcObject) {
        return null;
    }

    canvas.width = video.videoWidth || 960;
    canvas.height = video.videoHeight || 720;

    const context = canvas.getContext("2d");
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    return canvas.toDataURL("image/jpeg", 0.88);
}

async function sendAttendance() {
    const resultBox = document.getElementById("resultBox");
    const maSinhVien = document.getElementById("maSinhVien").value.trim();
    const loaiKiemTra = document.getElementById("loaiKiemTra").value;
    const challenge = document.getElementById("challengeText").innerText;

    if (!maSinhVien) {
        resultBox.innerHTML = "Vui lòng nhập mã sinh viên.";
        return;
    }

    const image = captureImage();
    if (!image) {
        resultBox.innerHTML = "Bạn cần mở camera trước khi xác nhận.";
        return;
    }

    resultBox.innerHTML = "Đang gửi ảnh lên hệ thống để kiểm tra...";

    try {
        const response = await fetch(VERIFY_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                ma_sinh_vien: maSinhVien,
                loai_kiem_tra: loaiKiemTra,
                challenge: challenge,
                image: image
            })
        });

        const data = await response.json();

        if (data.row) {
            resultBox.innerHTML = `
                <div>Kết quả: ${data.row.ket_qua}</div>
                <div>Mã nhập: ${data.row.ma_sinh_vien_nhap}</div>
                <div>Mã nhận diện: ${data.row.ma_sinh_vien_nhan_dien || "Không có"}</div>
                <div>Họ tên: ${data.row.ho_ten || "Không có"}</div>
                <div>Độ tin cậy: ${data.row.do_tin_cay || "Không có"}</div>
                <div>Ghi chú: ${data.row.ghi_chu || ""}</div>
            `;
        } else {
            resultBox.innerHTML = data.message || "Không có phản hồi từ hệ thống.";
        }
    } catch (error) {
        resultBox.innerHTML = "Lỗi gửi dữ liệu về server. Hãy kiểm tra app_web.py còn đang chạy không.";
    }
}
