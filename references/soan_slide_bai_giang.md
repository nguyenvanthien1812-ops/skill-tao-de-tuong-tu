# CẨM NANG THIẾT KẾ SLIDE BÀI GIẢNG POWERPOINT (16:9) CHUẨN GDPT 2018

---

## 🌟 8 NGUYÊN TẮC VÀNG CỦA BÀI GIẢNG TRÌNH CHIẾU CHUẨN SƯ PHẠM

1. **Loại bỏ 100% slide hành chính rườm rà**:
   - Tuyệt đối không đưa các phần: *"Mục tiêu bài học", "Năng lực số và AI", "Phẩm chất và năng lực", "Tiến trình dạy học", "Yêu cầu cần đạt"* vào slide.
   - Bài giảng đi thẳng vào tiến trình dạy học trực quan trên lớp: `Trang bìa` $\to$ `Khởi động` $\to$ `Hình thành kiến thức mới` $\to$ `Luyện tập` $\to$ `Vận dụng & Dặn dò`.

2. **Tiến trình dạy học tương tác 3 bước trực quan trên từng Slide nội dung**:
   * **Bước 1 — Quan sát kênh hình / Đọc SGK**: Đặt hình ảnh SGK hoặc hình mô phỏng to rõ ở vị trí trung tâm hoặc cột bên trái.
   * **Bước 2 — Câu hỏi thảo luận phát vấn**: Đặt câu hỏi định hướng ngắn gọn để học sinh suy nghĩ, thảo luận cặp đôi/nhóm.
   * **Bước 3 — Khung "💡 Em cần ghi nhớ"**: Đóng khung bo góc nổi bật chứa kiến thức trọng tâm chốt lại để học sinh ghi vào vở.

3. **Ngôn ngữ lớp học chuẩn mực sư phạm (Classroom Language)**:
   - Dùng ngôn ngữ giáo viên nói với học sinh trên lớp: *"Quan sát hình và trả lời câu hỏi"*, *"Thảo luận nhóm 2 phút"*, *"💡 Em cần ghi nhớ:"*.
   - Tuyệt đối KHÔNG dùng các từ ngữ lý luận dạy học như *"Kênh hình", "Câu hỏi phát vấn", "Học sinh ghi vào vở", "Kiểm tra đánh giá"*.

4. **100% Native DrawingML — Chống triệt để lỗi đè chữ (Zero Text Overlap)**:
   - Mọi khối hộp (Card), khung ghi nhớ, mũi tên, nút bấm đều được vẽ bằng hình khối vector chuẩn Microsoft Office (`DrawingML`).
   - Sử dụng font chữ tiêu chuẩn: **Times New Roman** (hoặc Calibri, Arial) với cỡ chữ to rõ:
     - Tiêu đề slide: 32–36pt (In đậm).
     - Đề mục chính: 24–28pt (In đậm).
     - Nội dung văn bản: 20–24pt.
     - Chú thích nhỏ nhất: $\ge$ 16pt.
     - Tuyệt đối không để chữ tràn khung hoặc đè lên nhau.

5. **Tỉ lệ khung hình màn chiếu 16:9 hiện đại**:
   - Kích thước chuẩn: Rộng 13.333 inches (33.867 cm), Cao 7.5 inches (19.05 cm) tương đương $1920 \times 1080$ Full HD.

6. **Phối màu sư phạm hài hòa, độ tương phản cao**:
   - Nền sáng tinh khôi (Trắng `#FFFFFF`, Kem nhạt `#F8FAFC`).
   - Khối bo góc viền tinh tế, bóng đổ nhẹ.
   - Màu nhấn chủ đạo theo môn học: Xanh dương học đường (`#1E40AF` / `#0284C7`), Xanh lá KHTN/Sinh học (`#15803D`), Đỏ cam Lịch sử/GDCD (`#C2410C`).

7. **Công thức Toán, Lý, Hóa chuẩn Native OMML**:
   - Sử dụng chuẩn công thức Office Math Markup Language (OMML) của Microsoft PowerPoint, mở lên nhấp đúp chuột sửa trực tiếp được ngay mà không cần cài thêm phần mềm ngoài.

8. **Tích hợp kịch bản lời bình phát thanh viên & Lồng tiếng AI Offline (CIT Voice Studio + Edge-TTS)**:
   - Tự động sinh văn bản lời giảng chi tiết của giáo viên vào ô **Slide Notes**.
   - Hỗ trợ `cit_voice_bridge.py` + `long_tieng_pptx.py` (tự động đánh thức **CIT Voice Studio Offline** khi cần, hỗ trợ **Giọng Nhân Bản của Thầy/Cô** + **25 giọng 3 miền 48 kHz**, dự phòng Edge-TTS) và `xuat_video_pptx.py` để xuất video bài giảng MP4 tự chạy.
   - Hỗ trợ giáo viên **nghe thử & chọn giọng trực tiếp ngay trên khung chat Antigravity** (`--preview`, `--preview-json`, `--set-default`, `--open-cit`) hoặc mở nhanh qua **`CHON_GIONG_DOC.bat`**.
