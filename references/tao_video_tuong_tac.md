# 🎬 HƯỚNG DẪN TẠO VIDEO TƯƠNG TÁC E-LEARNING (CHỐNG TUA NHANH + CÂU HỎI NHÚNG + GOOGLE SHEETS SYNC)

---

## 📌 GIỚI THIỆU TÍNH NĂNG

> [!IMPORTANT]
> **CHỈ THỊ BẮT BUỘC CHO AI AGENT KHI TẠO MỌI VIDEO TƯƠNG TÁC MỚI (ZERO-REGRESSION RULE):**
> 1. **BẮT BUỘC 100%** gọi hàm `build_interactive_video_html()` trong [`scripts/interactive_video_builder.py`](../scripts/interactive_video_builder.py) để kế thừa trọn vẹn Master Template [`templates/video_tuong_tac_template.html`](../templates/video_tuong_tac_template.html). **TUYỆT ĐỐI KHÔNG tự gõ lại code HTML/JS từ đầu** (để không bao giờ tái phát lỗi kẹt nút Đúng/Sai, lỗi mất chữ ô điền số, lỗi hộp thoại trôi xuống đáy trang hay lỗi YouTube chạy ngầm).
> 2. **QUY TẮC SƯ PHẠM MASTERY GATE (VƯỢT TRẠM ĐẾN KHI ĐÚNG):**
>    - **Khi học sinh trả lời SAI:** **TUYỆT ĐỐI KHÔNG hiện hộp `💡 Hướng dẫn & Giải thích`** (`hideExplanation()`), không lộ đáp án đúng, hiện nút **`⏪ Xem lại 30s bài giảng`** để học sinh tự suy nghĩ làm lại đến khi đúng (câu Đúng/Sai khóa nút còn lại 3 giây suy ngẫm chống bấm bừa 2 nút liên tiếp).
>    - **CHỈ khi học sinh trả lời ĐÚNG:** Mới hiện hộp **`💡 Hướng dẫn & Giải thích`**, cộng trọn **`+1 điểm` (1 câu hoàn thành)** và mở nút **`Tiếp tục bài học ▶️ (6s)`** để mọi học sinh kiên trì học hết video đều đạt chuẩn Hoàn thành $\ge 80\%$ (kèm thống kê số câu đúng ngay lần đầu cho Thầy Cô).
> 3. **QUY TẮC BẢO MẬT & ĐỔI MẬT KHẨU CHẾ ĐỘ THẦY CÔ (`TEACHER_PASSWORD`):**
>    - Cho phép giáo viên đặt mật khẩu riêng qua tham số `teacher_password="..."` trong `build_interactive_video_html()` (mặc định là `'123456'` nếu giáo viên không chỉ định), hoặc đổi mật khẩu trong 1 giây cho bài giảng/thư mục Netlify đã tạo sẵn bằng `update_teacher_password(target_path, new_password)` (CLI: `python scripts/interactive_video_builder.py --set-password "<MAT_KHAU_MOI>" "<DUONG_DAN_FILE_HOAC_THU_MUC>"`).
>    - **BẢO MẬT TUYỆT ĐỐI:** Trên giao diện HTML (`#teacherPwd`), **TUYỆT ĐỐI KHÔNG bao giờ ghi `placeholder="Mặc định: 123456"`** hay gợi ý mật khẩu trên màn hình để học sinh bấm vào không thể nhìn thấy mật mã mở khóa tua nhanh!
> 4. **CHỈ THỊ BÀN GIAO BƯỚC TIẾP THEO LÊN NETLIFY (BẮT BUỘC 100% SAU MỌI LỆNH):**
>    - Ngay sau khi thực hiện xong **BẤT KỲ** câu lệnh nào của giáo viên (Tạo mới Video Tương Tác từ YouTube, Tạo Video từ Giáo án Word/SGK, Sửa/thêm câu hỏi, hoặc Thay đổi mật khẩu Chế độ Thầy Cô), ở cuối câu trả lời, Agent **BẮT BUỘC PHẢI HIỂN THỊ KHUNG "🌐 BƯỚC TIẾP THEO ĐỂ ĐƯA LÊN WEB NETLIFY"** (xem mẫu chuẩn tại **Bước 3** bên dưới và Mục `6.1b` trong [`SKILL.md`](../SKILL.md)):
>      + Nếu là **bài tạo mới lần đầu**: Hướng dẫn rõ 5 bước vào `app.netlify.com` $\to$ `Projects` (`Sites`) $\to$ `Add new project` $\to$ `Deploy manually` $\to$ kéo **CẢ THƯ MỤC** (cấm kéo lẻ file `index.html` tránh lỗi 404) $\to$ đổi tên link đẹp tại `Project configuration -> Change project name` $\to$ mở khóa Chế độ Thầy Cô duyệt thử trước khi gửi Zalo.
>      + Nếu là **đổi mật khẩu / sửa bài đã có**: Hướng dẫn rõ 4 bước bấm vào **tên bài giảng cũ** trên `app.netlify.com` $\to$ vào tab **`Deploys`** $\to$ kéo thả đè **CẢ THƯ MỤC** vào khung cập nhật $\to$ bấm `Ctrl + F5` để **giữ nguyên 100% đường link cũ** đã gửi học sinh!

**Video Tương Tác E-Learning** là một file HTML độc lập (single-file, không cần server riêng) cho phép giáo viên:

| Tính năng | Mô tả |
|-----------|-------|
| 🔒 **Chống tua nhanh** | Học sinh không thể skip — video tự snap back khi cố tua |
| ❓ **Câu hỏi nhúng** | Video tự dừng tại các mốc định sẵn, hiện câu hỏi tương tác |
| ✅ **Phản hồi 1-chạm** | Bấm vào đáp án → ngay lập tức đổi màu + âm thanh (không cần nút Submit) |
| 📊 **Google Sheets Sync** | Điểm và trạng thái học sinh ghi vào Sheets thời gian thực |
| 🌐 **Deploy miễn phí** | Đưa lên Netlify (miễn phí, không cần hosting trả phí) |
| 📱 **Responsive** | Hoạt động trên điện thoại, máy tính bảng, laptop |

---

## 🔑 TỪ KHÓA KÍCH HOẠT

Khi giáo viên nói một trong các nhóm câu sau, agent kích hoạt ngay tính năng tương ứng (nếu giáo viên mới gõ câu ngắn chưa kèm dữ liệu, **bắt buộc phản hồi theo đúng kịch bản Mục `1️⃣7️⃣` hoặc Mục `1️⃣8️⃣` trong [`SKILL.md`](../SKILL.md)**):

1. **Nhóm kích hoạt Tạo Video Tương Tác từ đầu:**
   - *"tôi muốn tạo video tương tác"*, *"hướng dẫn tạo video tương tác"*
   - *"làm video có câu hỏi tương tác"*, *"video chống tua nhanh cho học sinh"*
   - *"tạo video e-learning"*, *"video tích hợp câu hỏi"*, *"làm video học sinh không tua được"*
   - *"tạo interactive video"*, *"video dừng hỏi câu hỏi"*, *"video ghi điểm vào google sheet"*
2. **Nhóm kích hoạt Làm Video & Video Tương Tác từ Giáo án Word hoặc Sách giáo khoa (SGK):**
   - *"làm video từ giáo án"*, *"làm video từ giáo án word"*, *"tạo video tương tác từ giáo án"*
   - *"làm video từ sách giáo khoa"*, *"làm video từ file sgk"*, *"tạo video tương tác từ sách giáo khoa"*, *"tạo video tương tác từ sgk"*
3. **Nhóm kích hoạt Thay đổi mật khẩu Chế độ Thầy Cô:**
   - *"tôi muốn thay đổi mật khẩu chế độ thầy cô"*, *"thay đổi mật khẩu chế độ thầy cô"*
   - *"đổi mật khẩu chế độ thầy cô"*, *"đổi mật khẩu thầy cô"*, *"đặt mật khẩu chế độ thầy cô"*

---

## 📋 BẢNG MENU 10 DẠNG CÂU HỎI & TRỌN BỘ 5 CÂU LỆNH MẪU CHI TIẾT CHO GIÁO VIÊN (COPY-PASTE NGAY)

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎯 BẢNG MENU 10 DẠNG CÂU HỎI TƯƠNG TÁC CHUẨN GDPT 2018 (THẦY/CÔ TÙY CHỌN)
(Chỉ cần gọi tên tiếng Việt hoặc để AI tự phối hợp đa dạng — không cần nhớ mã kỹ thuật)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 1. Trắc nghiệm 1 lựa chọn (A, B, C, D)        [mcq]      - Chạm 1 lần chấm ngay, khóa nút sai chống chạm đúp.
 2. Đúng / Sai đơn (1 nhận định)               [tf]       - Chọn ĐÚNG hoặc SAI (sai khóa 3s suy ngẫm chống bấm bừa).
 3. Đúng / Sai đa mệnh đề (4 ý a, b, c, d)     [tf_group] - Chuẩn Phần II Bộ GD&ĐT; sai chỉ báo tổng số ý đúng (vd 2/4), không lộ ý sai.
 4. Trắc nghiệm nhiều đáp án đúng (Checkbox ☐) [multi]    - Tích chọn tất cả các khẳng định đúng (từ 2 đáp án đúng trở lên).
 5. Điền đáp án ngắn / Điền số                 [fill]     - Gõ số nguyên, số âm, thập phân (3,5 = 3.5) hoặc từ khóa ngắn.
 6. Điền khuyết nhiều chỗ trống (1), (2), (3)  [cloze]    - Chạm từ gợi ý trong ngân hàng từ HOẶC gõ trực tiếp vào ô trống.
 7. Chạm / Ghép thẻ vào 1 ô kết quả            [drag]     - Chạm chọn 1 thẻ hoặc ghép chuỗi nhiều thẻ từ ngân hàng bên dưới.
 8. Nối cặp tương ứng 2 cột (Cột A <-> Cột B)  [match]    - Chạm 1 ô Cột A + chạm 1 ô Cột B gắn nhãn màu (Cặp 1, Cặp 2...).
 9. Sắp xếp thứ tự quy trình / dãy số          [order]    - Dùng nút ▲ / ▼ hoặc chạm 2 thẻ để đổi chỗ theo đúng trình tự.
10. Phân loại thẻ vào 2–4 nhóm kiến thức       [classify] - Chạm thẻ dữ kiện rồi chạm vào Rổ/Nhóm tương ứng để phân loại.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📌 BỘ 6 CÂU LỆNH MẪU TẠO & QUẢN TRỊ VIDEO TƯƠNG TÁC E-LEARNING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🟢 MẪU 1 — ĐÃ CÓ VIDEO YOUTUBE, AI TỰ SOẠN CÂU HỎI TƯƠNG TÁC TỪ ĐẦU:
   "Em hãy tạo giúp tôi 1 trang Web Video Tương Tác E-Learning hoàn chỉnh với thông tin sau:
    - Môn & Lớp: [Ví dụ: Toán 6 - Bộ sách Kết nối tri thức]
    - Tên bài học: [Ví dụ: Bài 6 - Lũy thừa với số mũ tự nhiên]
    - Giáo viên & Trường: [Ví dụ: GV Nguyễn Thiện - Trường THCS Ứng Hòe]
    - Link video YouTube bài giảng: [https://youtu.be/VIDEO_ID]
    - Thời lượng video: [Ví dụ: 14 phút 20 giây]
    - Link Web App Google Sheets: [Dán link .../exec HOẶC ghi 'Hướng dẫn tôi tạo Sổ điểm Google Sheets']
    - Mật khẩu Chế độ Thầy Cô: [Nhập mật khẩu riêng, ví dụ: Thien2026 - để trống mặc định là 123456]
    - Các dạng câu hỏi muốn dùng: [Ghi 'Tự phối hợp đa dạng trong 10 dạng' HOẶC ghi tên các dạng muốn có: ví dụ Trắc nghiệm, Đúng/Sai 4 ý a-b-c-d, Nối cặp A-B, Điền khuyết, Sắp xếp thứ tự, Phân loại nhóm...]
    - Yêu cầu: Tự thiết kế [5 - 8] câu hỏi tương tác đa dạng từ bộ 10 dạng chuẩn GDPT 2018 rải đều theo mạch bài giảng; chống tua nhanh 100%; trả lời ĐÚNG mới hiện giải thích; đóng gói thư mục chuẩn ra ngoài Desktop để kéo thả lên Netlify."

🔵 MẪU 2 — ĐÃ CÓ VIDEO YOUTUBE + ĐÍNH KÈM FILE GIÁO ÁN WORD (.DOCX) HOẶC SÁCH GIÁO KHOA (PDF/ẢNH):
   "Dựa vào file Giáo án Word / Sách giáo khoa tại: '[Kéo thả file HOẶC dán đường dẫn Copy as path]' và video YouTube dưới đây, em hãy tạo trang Web Video Tương Tác E-Learning:
    - Môn & Lớp: [Ví dụ: KHTN 7 - Kết nối tri thức] - Tên bài học: [Bài 22 - Quang hợp ở thực vật]
    - Giáo viên & Trường: [Tên Thầy/Cô - Tên trường]
    - Link video YouTube bài giảng: [https://youtu.be/VIDEO_ID] (Thời lượng: [15 phút 30 giây])
    - Link Web App Google Sheets: [Dán link .../exec HOẶC ghi 'Hướng dẫn tôi tạo Sổ điểm Google Sheets']
    - Mật khẩu Chế độ Thầy Cô: [Nhập mật khẩu riêng, ví dụ: KHTN7@2026]
    - Các dạng câu hỏi muốn dùng: [Ghi 'Tự phối hợp đa dạng trong 10 dạng' HOẶC ghi tên các dạng muốn có]
    - Yêu cầu: Đọc kỹ file Giáo án / SGK đính kèm để thiết kế [5 - 7] trạm câu hỏi bám sát 100% định nghĩa, ký hiệu, ví dụ và Yêu cầu cần đạt của tiết dạy trên lớp; đóng gói thư mục chuẩn ra Desktop."

🟣 MẪU 3 — CHƯA CÓ VIDEO: LÀM TRỌN GÓI TỪ FILE GIÁO ÁN WORD (.DOCX) HOẶC FILE/ẢNH SÁCH GIÁO KHOA:
   "Hiện tại tôi chưa có video bài giảng, mới chỉ có tài liệu tại: '[Kéo thả file Giáo án Word .docx / PDF SGK / Ảnh chụp trang SGK HOẶC dán đường dẫn Copy as path]'.
    Em hãy làm trọn gói từ đầu giúp tôi ra cả Video bài giảng MP4 lẫn Trang Web Video Tương Tác:
    - Môn & Lớp: [...] - Tên bài học: [...] - Giáo viên & Trường: [...]
    - Giọng đọc AI lồng tiếng: [Cô Hoài My (Nữ miền Bắc) / hoặc Thầy Nam Minh (Nam miền Bắc)]
    - Hình thức sử dụng: [Online qua YouTube + Netlify / hoặc Offline dạy trực tiếp trên TV lớp học]
    - Link Web App Google Sheets: [Dán link .../exec HOẶC ghi 'Hướng dẫn tôi tạo Sổ điểm Google Sheets']
    - Mật khẩu Chế độ Thầy Cô: [Nhập mật khẩu riêng, ví dụ: Thien2026]
    - Các dạng câu hỏi muốn dùng: [Ghi 'Tự phối hợp đa dạng trong 10 dạng' HOẶC ghi tên các dạng muốn có]
    - Yêu cầu: (1) Bóc tách nội dung & hình ảnh gốc từ Giáo án/SGK, lập bảng kịch bản Slide + danh sách câu hỏi gửi tôi duyệt; (2) Tạo Slide PowerPoint 16:9 chuẩn sư phạm, viết lời giảng vào Notes, lồng tiếng AI và kết xuất Video MP4 Full HD 1080p; (3) Căn đúng mốc giây từng phần trong video vừa xuất để đóng gói Trang Web Video Tương Tác ra ngoài Desktop."

🟠 MẪU 4 — ĐÃ CÓ VIDEO YOUTUBE + GIÁO VIÊN ĐÃ TỰ SOẠN SẴN CÂU HỎI (DÙNG DẠNG NÀO GIỮ DÒNG ĐÓ, XÓA DÒNG KHÔNG DÙNG):
   "Em hãy tạo video tương tác cho video YouTube [https://youtu.be/VIDEO_ID] (thời lượng [14:20]):
    - Môn & Lớp: [...] - Tên bài: [...] - Giáo viên & Trường: [...]
    - Link Web App Google Sheets: [Dán link .../exec]
    - Mật khẩu Chế độ Thầy Cô: [Mật khẩu riêng, ví dụ: 246810]
    - Danh sách các trạm câu hỏi (giữ lại các dạng muốn dùng):
      + Trạm 1 (phút 02:30 - Trắc nghiệm 1 đáp án): [Câu hỏi | A... B... C... D... | Đáp án đúng | Giải thích]
      + Trạm 2 (phút 04:00 - Đúng/Sai đơn): [Nhận định | Đáp án: Đúng hoặc Sai | Giải thích]
      + Trạm 3 (phút 05:30 - Đúng/Sai 4 ý a,b,c,d): [Đề dẫn | a) ... (Đúng/Sai); b) ... (Đúng/Sai); c) ... (Đúng/Sai); d) ... (Đúng/Sai) | Giải thích]
      + Trạm 4 (phút 07:00 - Chọn nhiều đáp án đúng): [Câu hỏi | Các phương án | Các đáp án đúng | Giải thích]
      + Trạm 5 (phút 08:20 - Điền đáp án ngắn/số): [Câu hỏi | Đáp án đúng | Giải thích]
      + Trạm 6 (phút 09:40 - Điền khuyết nhiều chỗ trống): [Đoạn văn có (1), (2), (3) | Đáp án (1), (2), (3) | Các từ gợi ý (nếu có) | Giải thích]
      + Trạm 7 (phút 11:00 - Ghép thẻ): [Câu hỏi | Các thẻ lựa chọn | Thẻ đúng | Giải thích]
      + Trạm 8 (phút 12:10 - Nối cặp 2 cột A-B): [Câu hỏi | Cặp 1: A1 - B1; Cặp 2: A2 - B2; Cặp 3: A3 - B3 | Giải thích]
      + Trạm 9 (phút 13:15 - Sắp xếp thứ tự): [Câu hỏi | Thứ tự đúng: Bước 1 -> Bước 2 -> Bước 3 | Giải thích]
      + Trạm 10 (phút 14:00 - Phân loại nhóm): [Câu hỏi | Nhóm 1: (các thẻ...); Nhóm 2: (các thẻ...) | Giải thích]"

🟡 MẪU 5 — ĐÃ CÓ SẴN FILE SLIDE POWERPOINT (.PPTX): VIẾT LỜI BÌNH -> LỒNG TIẾNG AI -> XUẤT VIDEO MP4 -> TẠO WEB VIDEO TƯƠNG TÁC:
   "Tôi đã có sẵn file bài giảng Slide PowerPoint (.pptx) tại: '[Kéo thả file .pptx vào chat HOẶC giữ Shift + Chuột phải vào file .pptx chọn Copy as path rồi dán vào đây]'.
    Em hãy thực hiện nối tiếp trọn gói từ file Slide này giúp tôi (Viết lời bình -> Lồng tiếng AI -> Xuất Video MP4 -> Tạo Web Video Tương Tác):
    - Môn & Lớp: [...] - Tên bài học: [...] - Giáo viên & Trường: [...]
    - Giọng đọc AI lồng tiếng cho Slide: [Cô Hoài My (Nữ miền Bắc truyền cảm) / hoặc Thầy Nam Minh (Nam miền Bắc trầm ấm)]
    - Hình thức sử dụng Video Tương Tác: [Online qua YouTube + Netlify / hoặc Offline dạy trực tiếp trên TV lớp học]
    - Link Web App Google Sheets: [Dán link .../exec HOẶC ghi 'Hướng dẫn tôi tạo Sổ điểm Google Sheets']
    - Mật khẩu Chế độ Thầy Cô: [Nhập mật khẩu riêng, ví dụ: Thien2026]
    - Các dạng câu hỏi muốn dùng: [Ghi 'Tự phối hợp đa dạng trong 10 dạng' HOẶC ghi tên các dạng muốn có]
    - Yêu cầu: (1) Đọc các slide trong file .pptx, viết lời bình giảng dạy tự nhiên vào Notes của từng slide và đề xuất [5 - 7] câu hỏi tương tác bám sát slide; (2) Lồng tiếng AI chuẩn phát thanh viên, tự đo mốc giây (_SlideTimeline.json) và kết xuất Video bài giảng Full HD 1080p (.mp4); (3) Căn đúng mốc giây kết thúc từng slide kiến thức trong video vừa xuất để đóng gói Trang Web Video Tương Tác chống tua nhanh hoàn chỉnh ngoài Desktop."

🔑 MẪU 6 — ĐỔI MẬT KHẨU CHẾ ĐỘ THẦY CÔ CHO BÀI GIẢNG ĐÃ TẠO SẴN:
   "Em hãy đổi mật khẩu Chế độ Thầy Cô của bài giảng tại đường dẫn: '[Đường dẫn thư mục Web_Video_Tuong_Tac_... hoặc file index.html]' thành mật khẩu mới là: '[Mật khẩu mới, ví dụ: Toan6@2026]' giúp thầy/cô."

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 📚 QUY TRÌNH CHI TIẾT A–Z: LÀM VIDEO BÀI GIẢNG & VIDEO TƯƠNG TÁC TỪ GIÁO ÁN WORD (.DOCX) HOẶC FILE SÁCH GIÁO KHOA (PDF / ẢNH CHỤP)

Khi giáo viên chưa có sẵn video bài giảng (hoặc muốn nội dung video & câu hỏi tương tác khớp tuyệt đối với hồ sơ bài dạy của mình), hệ thống hỗ trợ **3 kịch bản thực chiến** từ tài liệu Giáo án Word / Sách giáo khoa:

### 1. Phân loại 3 kịch bản đầu vào từ Giáo án Word & Sách giáo khoa

| Kịch bản thực tế | Đầu vào Giáo viên cung cấp | Quy trình AI thực hiện tự động |
| :--- | :--- | :--- |
| **Kịch bản A *(Làm mới từ con số 0 — Chưa có video)*** | Chỉ có file **Giáo án Word (`.docx`)** hoặc **file SGK (`.pdf`)** hoặc **Ảnh chụp các trang SGK** | Chạy trọn gói 6 bước: Bóc tách chữ & ảnh gốc $\to$ Duyệt Storyboard & bộ câu hỏi $\to$ Sinh Slide `.pptx` 16:9 chuẩn sư phạm $\to$ Viết lời giảng vào Notes $\to$ Lồng tiếng AI & đo mốc giây từng slide (`_SlideTimeline.json`) $\to$ Kết xuất **Video `.mp4` Full HD 1080p** $\to$ Đóng gói **Web Video Tương Tác**! |
| **Kịch bản B *(Đã có Video YouTube + Kèm Giáo án Word / SGK)*** | Link YouTube bài giảng + File **Giáo án Word (`.docx`)** hoặc **SGK (`.pdf`/ảnh)** | Dùng `scripts/boc_tach_tai_lieu.py` đọc toàn bộ Giáo án/SGK để trích xuất đúng định nghĩa, công thức, ký hiệu, ví dụ và Yêu cầu cần đạt của tiết học $\to$ Thiết kế bộ 5–7 trạm câu hỏi tương tác chuẩn xác 100% $\to$ Gắn vào video YouTube qua `interactive_video_builder.py`. |
| **Kịch bản C *(Đã có sẵn Slide PowerPoint `.pptx` nhưng chưa có Video)*** | File bài chiếu **PowerPoint (`.pptx`)** của giáo viên | Dùng `them_loi_binh_pptx.py` đọc từng slide & viết lời giảng truyền cảm vào Notes $\to$ `long_tieng_pptx.py` lồng tiếng AI + xuất `_SlideTimeline.json` $\to$ `xuat_video_pptx.py` kết xuất **Video `.mp4` 1080p** $\to$ Đóng gói **Web Video Tương Tác**! |

---

### 2. Chi tiết 6 Bước Tự Động Hóa Khép Kín cho Kịch bản A (Từ Giáo án Word / SGK $\to$ Video MP4 $\to$ Web Video Tương Tác)

#### 🔹 Bước A1: Bóc tách toàn bộ văn bản & hình ảnh phân giải gốc từ Giáo án Word hoặc SGK PDF
- Agent chạy công cụ tích hợp sẵn trong Skill:
  ```bash
  python scripts/boc_tach_tai_lieu.py "<duong_dan_giao_an.docx_hoac_sgk.pdf>" -o extracted_lesson/
  ```
-*(Nếu giáo viên gửi ảnh chụp trang SGK bằng điện thoại, Agent đọc trực tiếp nội dung và sơ đồ từ các bức ảnh đính kèm).*
- Kết quả thu được: File văn bản cấu trúc `extracted_lesson/content.txt` và toàn bộ hình vẽ/sơ đồ gốc sắc nét trong `extracted_lesson/images/`.

#### 🔹 Bước A2: Thiết kế Bảng Phác Thảo Kịch Bản (Storyboard) + Bộ Câu Hỏi Tương Tác trình Giáo viên duyệt
- **Quy tắc lọc nội dung sư phạm:** Loại bỏ 100% mục hành chính trong giáo án (*Mục tiêu, Năng lực số, Thiết bị dạy học, Bảng 2 cột hành chính*), chỉ chắt lọc mạch kiến thức dành cho học sinh theo tiến trình: `Trang bìa` $\to$ `Khởi động` $\to$ `Mục 1, Mục 2, Mục 3...` (mỗi mục đi theo 3 bước: *Quan sát hình ảnh $\to$ Câu hỏi gợi mở $\to$ 💡 Em cần ghi nhớ*) $\to$ `Luyện tập & Tổng kết`.
- **Quy tắc đặt Trạm câu hỏi tương tác:** Ngay sau slide chốt kiến thức (`💡 Em cần ghi nhớ`) của mỗi mục lớn, đặt **1 Trạm câu hỏi tương tác** (`mcq`, `tf`, `fill`, hoặc `drag`) kiểm tra đúng đơn vị kiến thức vừa giảng xong.
- Agent trình bảng tóm tắt các Slide + danh sách 5–7 câu hỏi tương tác lên khung chat để Giáo viên xác nhận (hoặc góp ý chỉnh sửa nếu cần).

#### 🔹 Bước A3: Khởi tạo Slide PowerPoint 16:9 chuẩn mực & Ghi lời giảng vào Notes
- Agent sử dụng [`scripts/tao_slide_chuan.py`](../scripts/tao_slide_chuan.py) dựng file `[TenBai]_ChuanSuPham.pptx` (tỉ lệ 16:9, font `Times New Roman`, công thức Toán/Lý/Hóa chuẩn Native OMML không đè chữ, chèn hình ảnh gốc từ `extracted_lesson/images/` hoặc hình vẽ Matplotlib 300 DPI).
- Tiếp theo, Agent dùng [`scripts/them_loi_binh_pptx.py`](../scripts/them_loi_binh_pptx.py) ghi lời giảng chi tiết, thân thiện như thầy cô đang giảng bài trên lớp vào ô **Notes** của từng slide (xuất ra `[TenBai]_CoLoiBinh.pptx`).

#### 🔹 Bước A4: Lồng tiếng AI chuẩn phát thanh viên (CIT Offline 48kHz / Giọng Thầy Cô + Edge-TTS) & Đo chính xác mốc giây từng Slide (`_SlideTimeline.json`)
- Agent chạy công cụ lồng tiếng tự động (tự động đánh thức **CIT Voice Studio Offline** nếu đã cài; ưu tiên giọng nhân bản của Thầy/Cô hoặc 25 giọng 3 miền; dự phòng Edge-TTS nếu chưa cài CIT):
  ```bash
  # --voice auto: Ưu tiên giọng ưa thích đã ghim / Giọng Nhân Bản của Thầy Cô / CIT Offline (Cách 3)
  # Hoặc truyền tên giọng cụ thể: --voice "Hải Đăng", --voice "Trúc Ly", hoặc --voice 1 / 2 (Edge-TTS)
  python scripts/long_tieng_pptx.py "<duong_dan_CoLoiBinh.pptx>" --voice auto
  ```
- Nếu giáo viên chưa chọn được giọng ưng ý, hướng dẫn mở **`CHON_GIONG_DOC.bat`** (hoặc `python scripts/cit_voice_bridge.py --web-ui`) để nghe thử từng giọng & thu âm giọng thật 5–8 giây trước khi lồng tiếng.
- Script tự động:
  1. Chuyển toàn bộ lời giảng ở từng slide thành giọng đọc AI truyền cảm và nhúng trực tiếp vào PowerPoint (`[TenBai]_CoLoiBinh_DaLongTieng.pptx`).
  2. Tự động đặt thời gian chuyển trang khớp khít với độ dài giọng đọc của từng slide.
  3. **Xuất tự động file `[TenBai]_CoLoiBinh_DaLongTieng_SlideTimeline.json`** lưu chính xác thời điểm kết thúc (`end_sec` và `end_mmss`) của từng slide — giúp đặt các Trạm câu hỏi Video Tương Tác **chuẩn xác đến từng giây**, không bao giờ bị cắt ngang khi giọng AI đang đọc dở câu!

#### 🔹 Bước A5: Kết xuất ra file Video Bài Giảng Full HD 1080p (`.mp4`)
- Agent gọi trực tiếp bộ giải mã video của Microsoft PowerPoint trên máy Windows:
  ```bash
  python scripts/xuat_video_pptx.py "<duong_dan_DaLongTieng.pptx>"
  ```
- Thu được file video hoàn chỉnh `[TenBai]_CoLoiBinh_DaLongTieng_Video.mp4` (Full HD `1920x1080`, `30fps`, âm thanh trong trẻo).

#### 🔹 Bước A6: Đóng gói thành Trang Web Video Tương Tác E-Learning (2 phương án linh hoạt cho Giáo viên)
- **🌐 Phương án 1 — Giao bài tập Online qua Zalo cho học sinh toàn khối học trên Điện thoại / Máy tính *(Khuyên dùng)*:**
  1. Giáo viên mở [studio.youtube.com](https://studio.youtube.com) (hoặc nút biểu tượng Máy quay `➕ Tạo -> Tải video lên` trên YouTube), tải file `.mp4` vừa xuất lên ở chế độ **Không công khai (Unlisted)** hoặc **Công khai** (chỉ mất ~1 phút) rồi copy đường link `https://youtu.be/...` gửi vào khung chat cho AI.
  2. AI lấy chính xác các mốc `end_sec` từ file `_SlideTimeline.json` ở Bước A4 để đặt `time` cho từng câu hỏi trong `checkpoints`, gọi `build_interactive_video_html()` + `package_netlify_folder()` xuất thư mục `Web_Video_Tuong_Tac_...` ra ngoài **Desktop**.
  3. Giáo viên kéo thả thư mục đó vào [app.netlify.com](https://app.netlify.com) (3 giây) là có đường link Web gửi Zalo cho học sinh!
- **🖥️ Phương án 2 — Dạy & Kiểm tra Offline trực tiếp trên Máy tính / TV cảm ứng lớp học *(Không cần đăng YouTube)*:**
  1. AI copy trực tiếp file `.mp4` vừa xuất vào trong thư mục bài giảng (cùng cấp với `index.html`) và truyền `local_video_path="./Ten_Video.mp4"`, `video_duration=<total_duration_sec từ _SlideTimeline.json>`.
  2. Nhờ kiến trúc **Dual-Engine (`file://` + HTTPS)** tích hợp sẵn trong Master Template, giáo viên chỉ cần copy thư mục đó ra USB hoặc mở thẳng `index.html` trên máy chiếu/TV lớp học là video phát Offline mượt mà 100% kèm đầy đủ khóa chống tua nhanh và các trạm câu hỏi tương tác!

---

### 3. Chi tiết 4 Bước Tự Động Hóa Khép Kín cho Kịch bản C / Mẫu 5 (Đã có sẵn file Slide PowerPoint `.pptx` $\to$ Viết lời bình $\to$ Lồng tiếng AI $\to$ Xuất Video MP4 $\to$ Tạo Web Video Tương Tác)

Khi giáo viên đã có sẵn file trình chiếu `.pptx` và chọn **Mẫu 5**:
1. **Bước C1 — Đọc nội dung từng Slide & Nạp lời bình giảng dạy vào Notes (`them_loi_binh_pptx.py`):**
   - Agent chạy:
     ```bash
     python scripts/them_loi_binh_pptx.py "<duong_dan_file_slide.pptx>"
     ```
     để trích xuất toàn bộ nội dung văn bản trên từng slide và kiểm tra xem slide nào đã có hay chưa có Speaker Notes.
   - Agent biên soạn lời giảng truyền cảm, tự nhiên bằng văn nói (chuyển mọi ký hiệu Toán/Lý/Hóa sang cách đọc tiếng Việt chuẩn xác để giọng AI đọc mượt mà) và nạp vào từng slide:
     ```bash
     python scripts/them_loi_binh_pptx.py "<duong_dan_file_slide.pptx>" --inject-json "<file_notes.json>"
     ```
     (xuất ra file `<TenFile>_CoLoiBinh.pptx`), đồng thời thiết kế bộ `5 - 7` câu hỏi tương tác bám sát đúng nội dung các slide kiến thức.
2. **Bước C2 — Lồng tiếng AI phát thanh viên & Xuất bảng mốc giây từng Slide (`long_tieng_pptx.py`):**
   - Agent chạy:
     ```bash
     # --voice auto: Tự động đánh thức CIT Voice Studio (Giọng Thầy Cô / 25 giọng 3 miền), dự phòng Edge-TTS
     python scripts/long_tieng_pptx.py "<duong_dan_CoLoiBinh.pptx>" --voice auto
     ```
   - Thu được file `<TenFile>_CoLoiBinh_DaLongTieng.pptx` và bảng mốc giây **`<TenFile>_CoLoiBinh_DaLongTieng_SlideTimeline.json`** ghi rõ `end_sec` & `end_mmss` của từng slide.
3. **Bước C3 — Kết xuất ra file Video bài giảng Full HD 1080p (`xuat_video_pptx.py`):**
   - Agent chạy:
     ```bash
     python scripts/xuat_video_pptx.py "<duong_dan_DaLongTieng.pptx>"
     ```
   - Thu được file `<TenFile>_CoLoiBinh_DaLongTieng_Video.mp4` chuẩn Full HD `1920x1080`.
4. **Bước C4 — Đóng gói thành Trang Web Video Tương Tác E-Learning (`interactive_video_builder.py`):**
   - Agent lấy chính xác mốc `end_sec` của các slide chốt kiến thức trong `_SlideTimeline.json` làm thời điểm dừng `time` cho từng trạm câu hỏi trong `checkpoints`, rồi gọi `build_interactive_video_html()` + `package_netlify_folder()` xuất thư mục `Web_Video_Tuong_Tac_...` ra ngoài **Desktop** (hỗ trợ cả phát Online qua YouTube + Netlify hoặc chạy Offline trực tiếp file `.mp4` trên TV lớp học).

---

## ⚙️ LUỒNG LÀM VIỆC (WORKFLOW) — 5 BƯỚC

### Bước 0: Thu thập thông tin từ giáo viên

Agent hỏi GV (nếu chưa có) những thông tin sau:

| Thông tin cần | Ví dụ |
|---------------|-------|
| Tên bài học | Bài 6: Lũy thừa với số mũ tự nhiên |
| Môn + Lớp | Toán 6, SGK Kết nối tri thức |
| Link YouTube | `https://youtu.be/EaYtq5u1Wzw` → VIDEO_ID = `EaYtq5u1Wzw` |
| Link Google Sheets | `https://docs.google.com/spreadsheets/d/1ZYZ.../edit` → SHEET_ID = `1ZYZ...` |
| Số câu hỏi & thời điểm | 7 câu, tại các phút: 3:10, 4:15, 7:25, 8:50, 10:00, 11:35, 13:15 |
| Nội dung từng câu hỏi | GV cung cấp, hoặc agent đề xuất dựa trên nội dung bài |
| Mật khẩu Chế độ Thầy Cô *(tùy chọn)* | Mặc định `123456` — khuyên GV đặt mật khẩu riêng (ví dụ `Thien2026`, `246810`) |

---

### Bước 1: GV tạo Google Apps Script → lấy Web App URL

**Agent hướng dẫn GV từng bước:**

1. Mở Google Sheets → `Tiện ích mở rộng` → `Apps Script`
2. Xóa code mặc định, dán đoạn code Apps Script sau:

```javascript
// ============================================================
// APPS SCRIPT V4 — PHÂN LỚP TỰ ĐỘNG + THỐNG KÊ TỪNG LỚP
// ✅ Lớp mới → tự tạo tab  ✅ 1 HS = 1 dòng  ✅ Thống kê tự cập nhật
// ============================================================

const SUMMARY_SHEET = '📊 Tổng hợp';
const CLASS_PREFIX  = '';          // '' → tab "6A" | 'Lớp ' → tab "Lớp 6A"
const STAT_ROW      = 1;           // Dòng thống kê (dòng 1)
const STAT_ROW2     = 2;           // Dòng thống kê phụ (dòng 2)
const HEADER_ROW    = 3;           // Dòng header bắt đầu từ dòng 3
const DATA_START    = 4;           // Dữ liệu HS từ dòng 4

const CLASS_COLORS = [
  '#1B4F72','#145A32','#6E2F8C','#784212',
  '#1A5276','#0E6655','#922B21','#154360',
  '#4A235A','#1B2631'
];

// ── Hàm chính nhận POST từ video tương tác ──────────────────
function doPost(e) {
  const lock = LockService.getScriptLock();
  try { lock.waitLock(10000); }
  catch (err) { return ok({status:'busy'}); }

  try {
    const d     = JSON.parse(e.postData.contents);
    const name  = String(d.studentName  || '').trim();
    const cls   = String(d.studentClass || '').trim().toUpperCase();
    if (!name || !cls) return ok({status:'skip'});

    const score  = Number(d.score)          || 0;
    const total  = Number(d.totalQuestions) || 7;
    const pct    = total > 0 ? Math.round(score/total*100) : 0;
    const ts     = d.timestamp || new Date().toLocaleString('vi-VN');
    const status = d.status   || '🟡 Đang học';
    const detail = d.details  || '';

    // 1. Cập nhật sheet lớp
    const classSheet = getOrMakeClassSheet_(CLASS_PREFIX + cls);
    upsertStudent_(classSheet, name, [ts, name, score, total, pct+'%', status, detail], false);
    updateClassStats_(classSheet, cls, total);

    // 2. Cập nhật sheet Tổng hợp
    const sumSheet = getOrMakeSummarySheet_();
    upsertStudent_(sumSheet, name+'§'+cls, [ts, name, cls, score, total, pct+'%', status, detail], true);
    updateSummaryStats_(sumSheet, total);

    return ok({status:'success', class: CLASS_PREFIX+cls});
  } catch(err) {
    return ok({status:'error', msg: err.toString()});
  } finally {
    lock.releaseLock();
  }
}

// ── Upsert 1 học sinh (1 dòng duy nhất) ─────────────────────
function upsertStudent_(sheet, uniqueKey, rowValues, isSummary) {
  const lastRow = sheet.getLastRow();
  const keyColIdx = isSummary ? 10 : 9;

  let foundRow = -1;
  if (lastRow >= DATA_START) {
    const keys = sheet.getRange(DATA_START, keyColIdx, lastRow - DATA_START + 1, 1).getValues();
    for (let i = keys.length - 1; i >= 0; i--) {
      if (String(keys[i][0]).trim() === uniqueKey) {
        foundRow = i + DATA_START; break;
      }
    }
  }

  const stt = foundRow > 0
    ? sheet.getRange(foundRow, 1).getValue()
    : Math.max(0, lastRow - HEADER_ROW) + 1;

  const fullRow = [stt].concat(rowValues).concat([uniqueKey]);

  if (foundRow > 0) {
    sheet.getRange(foundRow, 1, 1, fullRow.length).setValues([fullRow]);
    colorRowByStatus_(sheet, foundRow, rowValues[5]);
  } else {
    sheet.appendRow(fullRow);
    const newRow = sheet.getLastRow();
    colorRowByStatus_(sheet, newRow, rowValues[5]);
    hideKeyColumn_(sheet, isSummary);
  }
}

function colorRowByStatus_(sheet, rowNum, status) {
  const col = sheet.getLastColumn();
  const rng = sheet.getRange(rowNum, 1, 1, col - 1);
  if (String(status).includes('HOÀN THÀNH')) {
    rng.setBackground('#D5F5E3');
  } else if (String(status).includes('Đang học')) {
    rng.setBackground('#FEF9E7');
  } else {
    rng.setBackground('#FFFFFF');
  }
}

function updateClassStats_(sheet, className, total) {
  const lastRow = sheet.getLastRow();
  if (lastRow < DATA_START) {
    writeStatPlaceholder_(sheet, className);
    return;
  }

  const numStudents  = lastRow - HEADER_ROW;
  const dataRange    = sheet.getRange(DATA_START, 1, numStudents, 8);
  const data         = dataRange.getValues();

  let sumScore = 0, countDone = 0, countInProgress = 0;
  data.forEach(row => {
    const score  = Number(row[3]) || 0;
    const status = String(row[6] || '');
    sumScore += score;
    if (status.includes('HOÀN THÀNH')) countDone++;
    else if (status.includes('Đang học') || status.includes('Vừa vào')) countInProgress++;
  });

  const avgScore = numStudents > 0 ? (sumScore / numStudents).toFixed(1) : 0;
  const avgPct   = total > 0 ? Math.round(sumScore / numStudents / total * 100) : 0;

  const statCell1 = sheet.getRange(STAT_ROW, 1, 1, 8);
  statCell1.merge();
  statCell1.setValue(`📊 THỐNG KÊ LỚP ${className}  —  Cập nhật: ${new Date().toLocaleTimeString('vi-VN')}`);
  statCell1.setBackground('#1B4F72');
  statCell1.setFontColor('#FFFFFF');
  statCell1.setFontWeight('bold');
  statCell1.setFontSize(11);
  statCell1.setHorizontalAlignment('center');

  const statCell2 = sheet.getRange(STAT_ROW2, 1, 1, 8);
  statCell2.merge();
  statCell2.setValue(
    `👥 Sĩ số đã vào học: ${numStudents}  |  ` +
    `✅ Hoàn thành: ${countDone} (${numStudents>0?Math.round(countDone/numStudents*100):0}%)  |  ` +
    `🟡 Đang học: ${countInProgress}  |  ` +
    `⭐ Điểm TB: ${avgScore}/${total} (${avgPct}%)`
  );
  statCell2.setBackground('#D6EAF8');
  statCell2.setFontColor('#1A5276');
  statCell2.setFontWeight('bold');
  statCell2.setFontSize(10);
  statCell2.setHorizontalAlignment('center');
}

function updateSummaryStats_(sheet, total) {
  const lastRow = sheet.getLastRow();
  if (lastRow < DATA_START) return;

  const numStudents = lastRow - HEADER_ROW;
  const data        = sheet.getRange(DATA_START, 1, numStudents, 9).getValues();

  const classStat = {};
  let totalDone = 0;
  data.forEach(row => {
    const cls    = String(row[3] || '');
    const status = String(row[7] || '');
    if (!classStat[cls]) classStat[cls] = { count:0, done:0 };
    classStat[cls].count++;
    if (status.includes('HOÀN THÀNH')) { classStat[cls].done++; totalDone++; }
  });

  const clsList = Object.entries(classStat)
    .sort((a,b) => a[0].localeCompare(b[0]))
    .map(([cls, s]) => `${cls}: ${s.count} HS (${s.done} xong)`)
    .join('   |   ');

  const statCell1 = sheet.getRange(STAT_ROW, 1, 1, 10);
  statCell1.merge();
  statCell1.setValue(`📊 TỔNG HỢP TẤT CẢ LỚP  —  Cập nhật: ${new Date().toLocaleTimeString('vi-VN')}`);
  statCell1.setBackground('#784212');
  statCell1.setFontColor('#FFFFFF');
  statCell1.setFontWeight('bold');
  statCell1.setFontSize(11);
  statCell1.setHorizontalAlignment('center');

  const statCell2 = sheet.getRange(STAT_ROW2, 1, 1, 10);
  statCell2.merge();
  statCell2.setValue(`👥 Tổng: ${numStudents} HS  |  ✅ Hoàn thành: ${totalDone}  |  ${clsList}`);
  statCell2.setBackground('#FDEBD0');
  statCell2.setFontColor('#784212');
  statCell2.setFontWeight('bold');
  statCell2.setFontSize(10);
  statCell2.setHorizontalAlignment('center');
}

function writeStatPlaceholder_(sheet, className) {
  const r1 = sheet.getRange(STAT_ROW, 1, 1, 8);
  r1.merge();
  r1.setValue(`📊 THỐNG KÊ LỚP ${className} — Chưa có học sinh`);
  r1.setBackground('#1B4F72'); r1.setFontColor('#FFFFFF'); r1.setFontWeight('bold');
  r1.setHorizontalAlignment('center');
}

function getOrMakeClassSheet_(sheetName) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh   = ss.getSheetByName(sheetName);
  if (sh) return sh;

  sh = ss.insertSheet(sheetName);
  const idx   = ss.getSheets().length - 1;
  const color = CLASS_COLORS[idx % CLASS_COLORS.length];
  sh.setTabColor(color);

  sh.getRange(STAT_ROW,  1, 1, 8).merge();
  sh.getRange(STAT_ROW2, 1, 1, 8).merge();

  sh.getRange(HEADER_ROW, 1, 1, 9).setValues([[
    'STT','Thời gian','Họ và tên','Điểm','Tổng câu','%','Trạng thái','Chi tiết','_key'
  ]]);
  const hdr = sh.getRange(HEADER_ROW, 1, 1, 9);
  hdr.setBackground(color); hdr.setFontColor('#FFF'); hdr.setFontWeight('bold');
  hdr.setHorizontalAlignment('center');
  sh.setFrozenRows(HEADER_ROW);

  [45,135,160,55,65,60,170,200].forEach((w,i) => sh.setColumnWidth(i+1, w));
  sh.hideColumns(9);
  return sh;
}

function getOrMakeSummarySheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh   = ss.getSheetByName(SUMMARY_SHEET);
  if (sh) return sh;

  sh = ss.insertSheet(SUMMARY_SHEET, 0);
  sh.setTabColor('#F39C12');
  sh.getRange(STAT_ROW,  1, 1, 10).merge();
  sh.getRange(STAT_ROW2, 1, 1, 10).merge();
  sh.getRange(HEADER_ROW, 1, 1, 10).setValues([[
    'STT','Thời gian','Họ và tên','Lớp','Điểm','Tổng câu','%','Trạng thái','Chi tiết','_key'
  ]]);
  const hdr = sh.getRange(HEADER_ROW, 1, 1, 10);
  hdr.setBackground('#784212'); hdr.setFontColor('#FFF'); hdr.setFontWeight('bold');
  hdr.setHorizontalAlignment('center');
  sh.setFrozenRows(HEADER_ROW);
  [45,135,165,60,55,65,60,170,200].forEach((w,i) => sh.setColumnWidth(i+1, w));
  sh.hideColumns(10);
  return sh;
}

function hideKeyColumn_(sheet, isSummary) {
  try { sheet.hideColumns(isSummary ? 10 : 9); } catch(e) {}
}

function ok(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doGet() {
  return ok({status:'ok', version:'V4-ClassStats'});
}
```

3. Nhấn **Triển khai** → **Triển khai mới** → **Ứng dụng web**
   - Ai có quyền truy cập: **Mọi người** (Anyone)
   - Nhấn **Triển khai** → Copy URL Web App
4. Gửi URL Web App cho agent (dạng: `https://script.google.com/macros/s/AKfycbw.../exec`)

> **Lưu ý quan trọng:** Mỗi lần sửa code Apps Script, phải tạo **phiên bản mới** (`Triển khai` → `Quản lý triển khai` → Chỉnh sửa → Phiên bản mới) thì thay đổi mới có hiệu lực!

---

### Bước 2: Agent tạo file HTML hoàn chỉnh

Agent dựa vào template bên dưới, thay thế các placeholder:

| Placeholder | Giá trị cần thay |
|-------------|-----------------|
| `YOUTUBE_VIDEO_ID` | ID video YouTube (ví dụ: `EaYtq5u1Wzw`) |
| `SCRIPT_WEB_APP_URL` | URL Apps Script Web App |
| `TÊN BÀI HỌC` | Tên bài đầy đủ (ví dụ: `Lũy Thừa Với Số Mũ Tự Nhiên - Toán 6`) |
| `TÊN GIÁO VIÊN` | Tên GV (ví dụ: `GV: Nguyễn Thiện (THCS Ứng Hòe)`) |
| `checkpoints[]` | Mảng câu hỏi theo cú pháp quy định (xem bên dưới) |
| `TỔNG_SỐ_CÂU` | Số nguyên (ví dụ: `7`) |
| `localStorage_KEY` | Key lưu local (ví dụ: `nls_toan6`) |

---

### Bước 3: Bàn giao & Hướng dẫn Giáo viên đưa lên Web Netlify (BẮT BUỘC HIỂN THỊ SAU KHI XONG LỆNH)

> [!IMPORTANT]
> Sau khi chạy xong `package_netlify_folder()` hoặc `update_teacher_password()`, Agent **BẮT BUỘC** gửi kèm hướng dẫn chi tiết từng cú click chuột dưới đây cho Giáo viên (phân rõ Đăng bài mới vs. Cập nhật bài cũ / Đổi mật khẩu):

#### ⚠️ Quy tắc sống còn chống lỗi `404 Page Not Found`:
- Netlify **KHÔNG nhận kéo thả lẻ 1 file `.html`**.
- Agent luôn dùng `package_netlify_folder()` tạo sẵn **1 thư mục ngoài Desktop** (ví dụ `C:\Users\...\Desktop\Web_Video_Tuong_Tac_Toan6`) bên trong chứa file đã đặt tên chuẩn là **`index.html`**.
- Giáo viên phải giữ nguyên ở ngoài Desktop và **cầm kéo CẢ THƯ MỤC VÀNG** thả vào Netlify!

#### 🆕 Trường hợp 3A — Đưa bài giảng MỚI lên Netlify lần đầu tiên (Chỉ mất 30 giây):
1. **Đăng nhập miễn phí:** Truy cập **[app.netlify.com](https://app.netlify.com)** $\to$ nếu lần đầu sử dụng, bấm **Sign up / Log in with Google** (đăng nhập bằng Gmail trong 10 giây, hoàn toàn miễn phí).
2. **Mở khung kéo thả:** Ở cột menu bên trái, bấm **`Projects`** *(hoặc **`Sites`** ở giao diện cũ)* $\to$ nhìn sang góc phải bấm nút **`Add new project`** *(hoặc `Add new site`)* $\to$ chọn dòng **`Deploy manually`**.
3. **Kéo thả cả thư mục:** Thu nhỏ cửa sổ trình duyệt, cầm **CẢ THƯ MỤC bài giảng ngoài Desktop** (ví dụ `Web_Video_Tuong_Tac_Toan6`) kéo thả vào vòng tròn / ô nét đứt giữa trang $\to$ chờ 3–5 giây hiện chữ **`Published`** màu xanh lá!
4. **Đổi tên đường link cho đẹp & dễ nhớ:**
   - Mặc định Netlify cấp tên ngẫu nhiên (ví dụ `https://magical-unicorn-12a3.netlify.app`).
   - Bấm vào mục **`Project configuration`** *(hoặc `Site configuration`)* $\to$ bấm nút **`Change project name`** *(hoặc `Change site name`)* $\to$ gõ tên bài viết liền không dấu nối bằng gạch ngang (ví dụ: `toan6-bai6-thcs-unghoe`) $\to$ bấm **`Save`**.
   - Nhận ngay link chính thức: `https://toan6-bai6-thcs-unghoe.netlify.app`.
5. **Kiểm duyệt bằng Chế độ Thầy Cô trước khi gửi học sinh:** Mở đường link vừa tạo $\to$ bấm nút **`⚙️ Thầy Cô: TẮT`** ở góc phải $\to$ nhập mật khẩu Thầy/Cô để nhảy kiểm tra nhanh từng trạm câu hỏi $\to$ bấm **`🔒 TẮT CHẾ ĐỘ THẦY CÔ`** rồi copy đường link gửi vào nhóm Zalo lớp!

#### 🔄 Trường hợp 3B — Cập nhật lại bài giảng ĐÃ CÓ trên Netlify (Sau khi ĐỔI MẬT KHẨU CHẾ ĐỘ THẦY CÔ hoặc SỬA/THÊM CÂU HỎI — Giữ nguyên 100% link cũ):
- **⚠️ Tuyệt đối KHÔNG bấm `Add new project`** (vì sẽ tạo ra link mới khác với link đã gửi cho học sinh!).
1. Mở **[app.netlify.com](https://app.netlify.com)** $\to$ tại danh sách **`Projects` (`Sites`)**, **nhấp chuột trực tiếp vào tên bài giảng cũ** cần cập nhật.
2. Trên thanh menu ngang của bài giảng đó, bấm chọn tab **`Deploys`**.
3. Cầm **CẢ THƯ MỤC bài giảng vừa đổi mật khẩu / sửa câu hỏi ngoài Desktop** kéo thả thẳng vào khung nét đứt *"Need to update your site? Drag and drop your site output folder here"*.
4. Chờ đúng 3 giây hiện chữ **`Published`** $\to$ mở lại đường link bài giảng bấm **`Ctrl + F5`** làm mới bộ nhớ đệm. **Đường link cũ đã gửi trong Zalo học sinh vẫn giữ nguyên 100%**, toàn bộ bảng điểm Google Sheets giữ nguyên, còn mật khẩu mới / câu hỏi mới có hiệu lực ngay lập tức!

---

## 🗂️ CẤU TRÚC `checkpoints[]` — CÚ PHÁP KHAI BÁO CÂU HỎI

### Dạng 1: Trắc nghiệm MCQ (Multiple Choice)

```javascript
{
  id: 1,
  time: 190,          // Thời điểm dừng (giây). Ví dụ: 3 phút 10 giây = 190
  type: 'mcq',
  question: 'Nội dung câu hỏi...',
  options: [
    'A. Phương án A',
    'B. Phương án B',
    'C. Phương án C',
    'D. Phương án D'
  ],
  correct: 1,          // Index đáp án đúng (0=A, 1=B, 2=C, 3=D)
  explanation: 'Giải thích chi tiết tại sao đáp án đúng...'
}
```

### Dạng 2: Đúng/Sai (True/False)

```javascript
{
  id: 4,
  time: 530,
  type: 'tf',
  question: 'Khẳng định sau ĐÚNG hay SAI: "..."',
  correct: false,      // true = ĐÚNG, false = SAI
  explanation: 'Giải thích...'
}
```

### Dạng 3: Điền số (Fill-in-the-Blank)

```javascript
{
  id: 3,
  time: 445,
  type: 'fill',
  question: 'Nội dung câu hỏi... Em hãy điền kết quả vào ô dưới đây:',
  correct: '7',        // Đáp án là chuỗi string (so sánh sau khi trim)
  explanation: 'Giải thích...'
}
```

> **Lưu ý:** `inputmode="numeric"` được tự động thêm vào ô nhập — bàn phím số tự bật trên điện thoại.
> Học sinh nhấn **Enter** hoặc bấm nút **"Kiểm tra →"** để nộp.

### Dạng 4 (Đã tích hợp sẵn 100% trên Điện thoại & Máy tính): Chạm / Ghép thẻ đáp án (`drag`)

Hỗ trợ cả chạm chọn 1 thẻ (`multiSelect: false`) hoặc ghép chuỗi nhiều thẻ (`multiSelect: true`):

```javascript
{
  id: 4,
  time: 445,
  type: 'drag',
  question: 'Chạm chọn thẻ đúng để điền vào chỗ trống: $2^3 \\cdot 2^4 = 2^x$, giá trị của $x$ là:',
  tiles: ['5', '6', '7', '8', '12'],
  correct: '7',
  multiSelect: false,
  explanation: 'Áp dụng quy tắc nhân hai lũy thừa cùng cơ số: $2^3 \\cdot 2^4 = 2^{3+4} = 2^7$, suy ra $x = 7$.'
}
```

### Dạng 5: Đúng / Sai Đa Mệnh Đề 4 Ý `a)`, `b)`, `c)`, `d)` Chuẩn Phần II Bộ GD&ĐT (`tf_group`)

Đặc biệt phù hợp với cấu trúc đề thi mới GDPT 2018 (mỗi câu gồm 1 đề dẫn chung và `2–4` mệnh đề `a)`, `b)`, `c)`, `d)` để xét tính Đúng/Sai sâu sắc). Khi học sinh làm sai một số ý, hệ thống **chỉ báo tổng số ý đã đúng (ví dụ: Đúng 2/4 mệnh đề)** chứ tuyệt đối không tô lộ từng ý sai để chống học sinh bấm đảo ngược mò đáp án:

```javascript
{
  id: 5,
  time: 510,
  type: 'tf_group',
  question: 'Cho lũy thừa $a^n$ với $a, n \\in \\mathbb{N}^*$. Xét tính Đúng hoặc Sai của từng mệnh đề dưới đây:',
  statements: [
    { label: 'a)', text: 'Giá trị của lũy thừa $2^3$ bằng $8$.', correct: true },
    { label: 'b)', text: 'Với mọi số tự nhiên $a \\neq 0$, ta có $a^0 = 0$.', correct: false },
    { label: 'c)', text: 'Khi nhân hai lũy thừa cùng cơ số: $a^m \\cdot a^n = a^{m+n}$.', correct: true },
    { label: 'd)', text: 'So sánh hai lũy thừa ta có $3^2 > 2^3$.', correct: true }
  ],
  explanation: 'a) Đúng vì $2^3 = 8$; b) Sai vì quy ước $a^0 = 1$ ($a \\neq 0$); c) Đúng theo quy tắc nhân hai lũy thừa cùng cơ số; d) Đúng vì $3^2 = 9 > 2^3 = 8$.'
}
```

### Dạng 6: Trắc Nghiệm Nhiều Đáp Án Đúng — Checkbox `☐` (`multi`)

Hiển thị `3–6` phương án có ô tích vuông `☐`, học sinh phải tích chọn **đầy đủ tất cả các phương án đúng** (không thiếu, không thừa):

```javascript
{
  id: 6,
  time: 580,
  type: 'multi',
  question: 'Chọn TẤT CẢ các số là số chính phương (bình phương của một số tự nhiên) trong danh sách dưới đây:',
  options: [
    'Số 9',
    'Số 12',
    'Số 16',
    'Số 20',
    'Số 25'
  ],
  correct: [0, 2, 4], // Chỉ số các đáp án đúng (0-based)
  explanation: 'Các số chính phương trong danh sách là: $9 = 3^2$, $16 = 4^2$ và $25 = 5^2$.'
}
```

### Dạng 7: Nối Cặp Tương Ứng 2 Cột A $\leftrightarrow$ B (`match` — Cơ chế Chạm-Để-Nối Tap-to-Match)

Cực kỳ trực quan trên cả điện thoại và máy tính: Học sinh chạm 1 ô ở **Cột A** rồi chạm 1 ô ở **Cột B** (hoặc ngược lại), hai ô tự động gắn chung màu sắc và nhãn **`Cặp 1`**, **`Cặp 2`**... Hỗ trợ thêm phương án nhiễu (`distractors`) ở Cột B và tự động xáo trộn vị trí Cột B:

```javascript
{
  id: 7,
  time: 650,
  type: 'match',
  question: 'Em hãy chạm nối mỗi phép tính ở Cột A với kết quả rút gọn tương ứng ở Cột B:',
  pairs: [
    { left: '$2^3 \\cdot 2^2$', right: '$2^5$' },
    { left: '$2^6 : 2^2$', right: '$2^4$' },
    { left: '$7^0$', right: '$1$' }
  ],
  distractors: ['$2^6$'], // Phương án nhiễu thêm vào Cột B (tùy chọn)
  explanation: 'Ta có: $2^3 \\cdot 2^2 = 2^{3+2} = 2^5$; $2^6 : 2^2 = 2^{6-2} = 2^4$; và $7^0 = 1$.'
}
```

### Dạng 8: Sắp Xếp Thứ Tự Quy Trình / Dãy Số (`order`)

Mảng `items` trong cấu hình lưu **thứ tự chuẩn đúng từ trên xuống dưới**. Khi mở câu hỏi trên video, hệ thống tự động xáo trộn vị trí; học sinh bấm nút **`▲` / `▼`** (hoặc chạm 2 thẻ để đổi chỗ nhanh trên điện thoại):

```javascript
{
  id: 8,
  time: 720,
  type: 'order',
  question: 'Em hãy sắp xếp thứ tự thực hiện các phép tính trong biểu thức KHÔNG có dấu ngoặc theo đúng quy tắc từ trước đến sau:',
  items: [
    'Nâng lên lũy thừa',
    'Nhân và chia',
    'Cộng và trừ'
  ],
  explanation: 'Thứ tự thực hiện phép tính đối với biểu thức không có dấu ngoặc là: Lũy thừa $\\rightarrow$ Nhân và chia $\\rightarrow$ Cộng và trừ.'
}
```

### Dạng 9: Điền Khuyết Nhiều Chỗ Trống Trong Đoạn Định Lý / Phương Trình (`cloze`)

Sử dụng ký hiệu `{{1}}`, `{{2}}`, `{{3}}` (hoặc `___`) ngay trong chuỗi `template`. Hỗ trợ tự động **2 chế độ**:
- **Chế độ A (Có `wordBank`):** Hiển thị ngân hàng thẻ từ gợi ý bên dưới để học sinh chạm điền vào từng ô trống `(1)`, `(2)` (không lo gõ sai dấu tiếng Việt trên điện thoại).
- **Chế độ B (Không truyền `wordBank` hoặc để `wordBank: []`):** Hiển thị các ô nhập trực tiếp ngay trong dòng (rất hợp khi điền nhiều hệ số cân bằng phương trình Hóa học hoặc điền nhiều số):

```javascript
{
  id: 9,
  time: 790,
  type: 'cloze',
  question: 'Hoàn thành phát biểu quy tắc nhân hai lũy thừa cùng cơ số:',
  template: 'Khi nhân hai lũy thừa cùng cơ số, ta giữ nguyên {{1}} và {{2}} các số mũ: $a^m \\cdot a^n =$ {{3}}.',
  blanks: ['cơ số', 'cộng', '$a^{m+n}$|a^{m+n}'],
  wordBank: ['cơ số', 'số mũ', 'cộng', 'nhân', '$a^{m+n}$', '$a^{m \\cdot n}$'],
  explanation: 'Quy tắc chuẩn SGK: Khi nhân hai lũy thừa cùng cơ số, ta giữ nguyên cơ số và cộng các số mũ: $a^m \\cdot a^n = a^{m+n}$.'
}
```

### Dạng 10: Phân Loại Thẻ Dữ Kiện Vào 2–4 Nhóm Kiến Thức (`classify`)

Phía trên là ngân hàng các thẻ dữ kiện (tự động chọn sẵn thẻ đầu tiên); học sinh chỉ cần **chạm 1 lần vào Rổ/Nhóm kiến thức** bên dưới để thả thẻ vào nhóm đó (chạm vào thẻ trong nhóm nếu muốn bỏ ra):

```javascript
{
  id: 10,
  time: 850,
  type: 'classify',
  question: 'Em hãy phân loại các số tự nhiên sau vào đúng nhóm Số nguyên tố hoặc Hợp số:',
  categories: ['Số nguyên tố', 'Hợp số'],
  items: [
    { text: 'Số 7', category: 0 },
    { text: 'Số 9', category: 1 },
    { text: 'Số 11', category: 0 },
    { text: 'Số 15', category: 1 }
  ],
  explanation: 'Số 7 và 11 chỉ có hai ước là 1 và chính nó nên là Số nguyên tố; số 9 (chia hết cho 3) và số 15 (chia hết cho 3, 5) là Hợp số.'
}
```

---

## 🎯 CÁC TÍNH NĂNG KỸ THUẬT QUAN TRỌNG

### F. Chế Độ Thầy Cô (Teacher Preview Mode)

- Mặc định: Học sinh bị khóa tua nhanh 100%.
- Thầy/Cô bấm vào nút **"⚙️ Cài đặt Thầy Cô"** trên góc phải $\to$ Nhập mật khẩu bí mật (mặc định: `123456`).
- Khi mở khóa thành công:
  - Thanh tiến độ mở khóa hoàn toàn: Thầy Cô có thể click hoặc kéo tua đến bất kỳ giây nào.
  - Xuất hiện danh sách các nút **[Trạm 1: 03:10] [Trạm 2: 04:15]...** để bấm vào là video nhảy ngay đến đúng trạm và bật câu hỏi kiểm tra lập tức!
  - Bấm nút **"🔒 Tắt Chế độ Thầy Cô"** để khóa lại như học sinh.

#### 🔑 Hướng Dẫn Chi Tiết 4 Tình Huống Thay Đổi Mật Khẩu Chế Độ Thầy Cô (Dành Cho Giáo Viên & AI)

> **Lưu ý bảo mật:** Ô nhập mật mã trên giao diện học sinh (`#teacherPwd`) đã được ẩn hoàn toàn mọi gợi ý mật khẩu mặc định (`placeholder="Nhập mật mã bảo mật dành riêng cho Thầy Cô..."`) để học sinh bấm vào nút `⚙️ Thầy Cô: TẮT` cũng không bao giờ nhìn thấy hay đoán được mật khẩu. Khi giáo viên hỏi *"tôi muốn thay đổi mật khẩu chế độ thầy cô"*, Agent bắt buộc hướng dẫn đầy đủ cả **4 tình huống** dưới đây:

1. **Tình huống 1 — Đặt mật khẩu riêng ngay từ đầu khi bắt đầu tạo bài giảng mới *(Khuyên dùng)*:**
   - Trong câu lệnh gửi AI khi tạo bài giảng mới, Giáo viên chỉ cần thêm 1 dòng:
     `- Mật khẩu Chế độ Thầy Cô: [Mật khẩu riêng, ví dụ: Thien2026]`
   - Agent truyền trực tiếp vào tham số `teacher_password="Thien2026"` của hàm `build_interactive_video_html()`.
2. **Tình huống 2 — Bài giảng đã tạo sẵn trên máy tính: Nhờ AI đổi tự động *(Chỉ mất 3 giây)*:**
   - Giáo viên lấy đường dẫn thư mục bài giảng (`Shift + Chuột phải -> Copy as path`, hoặc kéo thả file `index.html` vào khung chat) và gửi câu lệnh:
     ```text
     Em hãy đổi mật khẩu Chế độ Thầy Cô của bài giảng tại đường dẫn: "[Đường dẫn thư mục Web_Video_Tuong_Tac_... hoặc file index.html]" thành mật khẩu mới là: "[Mật khẩu mới]" giúp tôi.
     ```
   - Agent gọi hàm `update_teacher_password(target_path, new_password)` (hoặc chạy CLI `python scripts/interactive_video_builder.py --set-password "<MẬT_KHẨU_MỚI>" "<ĐƯỜNG_DẪN_THƯ_MỤC_HOẶC_FILE_HTML>"`) để cập nhật ngay file `index.html` mà giữ nguyên 100% câu hỏi và cấu hình Google Sheets.
3. **Tình huống 3 — Giáo viên tự đổi thủ công trên máy tính bằng Notepad *(10 giây, không cần mở AI)*:**
   - **Bước 1:** Mở thư mục bài giảng trên máy tính (ví dụ `Web_Video_Tuong_Tac_Toan6` ngoài Desktop).
   - **Bước 2:** Nhấp **chuột phải** vào file `index.html` $\to$ chọn **Open with (Mở bằng) $\to$ Notepad**.
   - **Bước 3:** Nhấn tổ hợp phím **`Ctrl + F`**, gõ `TEACHER_PASSWORD` rồi nhấn **Enter** để nhảy ngay tới dòng:
     `const TEACHER_PASSWORD = '123456';`
   - **Bước 4:** Sửa chuỗi bên trong cặp dấu nháy đơn `'...'` thành mật khẩu mới (ví dụ: `const TEACHER_PASSWORD = '246810';`).
   - **Bước 5:** Nhấn **`Ctrl + S`** để lưu lại và đóng Notepad.
4. **Tình huống 4 — Bài giảng ĐÃ ĐƯA LÊN WEB NETLIFY: Cập nhật mật khẩu mới lên Web mà KHÔNG BỊ ĐỔI LINK đã gửi học sinh *(3 giây)*:**
   - **Bước 1:** Sau khi file `index.html` trên máy đã đổi mật khẩu (qua Tình huống 2 hoặc 3), mở [app.netlify.com](https://app.netlify.com) $\to$ bấm vào **tên dự án bài giảng** cần cập nhật.
   - **Bước 2:** Chọn tab **`Deploys`** trên thanh menu ngang.
   - **Bước 3:** Kéo thả nguyên thư mục bài giảng vừa đổi mật khẩu (ví dụ `Web_Video_Tuong_Tac_Toan6`) vào khung nét đứt *"Drag and drop your site output folder here"*.
   - **Bước 4:** Chờ 3 giây hiện chữ **`Published`** $\to$ Mở lại đường link bài giảng nhấn **`Ctrl + F5`** để làm mới bộ nhớ đệm. **Đường link cũ đã gửi trong nhóm Zalo học sinh vẫn giữ nguyên 100%**, nhưng mật khẩu mới đã có hiệu lực ngay lập tức!

### G. Tự Động Bảo Lưu Tiến Độ (Smart Auto-Resume)

- Tự động ghi nhớ tiến độ học sinh vào `localStorage` (`nls_toan6_saved_progress`) theo thời gian thực (vị trí giây xem, trạm đã giải, điểm số).
- Nếu học sinh vô tình bị rớt mạng, hết pin, reload trang hoặc tắt trình duyệt:
  - Khi mở lại, hệ thống hiển thị bảng thông báo: *"Chào em [Tên], em có muốn tiếp tục học từ vị trí [mm:ss] không?"*
  - Bấm **"TIẾP TỤC HỌC ▶️"**: Nhảy ngay đến vị trí đang học dở, giữ nguyên điểm số và các trạm đã giải.
  - Bấm **"Học lại từ đầu 🔄"**: Bắt đầu lại từ đầu bài.


### A. Chống tua nhanh 100% (Anti-Skip System)

```javascript
// Theo dõi thời gian xem tối đa hợp lệ
let maxWatchedTime = 0;
const SKIP_TOLERANCE = 3; // Cho phép seek tối đa 3 giây phía trước

setInterval(() => {
  // BẮT BUỘC dừng quét khi bảng câu hỏi đang mở để không xóa chữ học sinh đang gõ!
  if (isQuizCurrentlyOpen()) return;

  const current = PlayerEngine.getTime();
  if (current > maxWatchedTime + 1.5 && !isTeacherMode) {
    PlayerEngine.seekTo(maxWatchedTime);
    AudioFX.playWarning();
    return;
  }
  maxWatchedTime = Math.max(maxWatchedTime, current);
}, 250); // Poll mỗi 250ms
```

**Lớp bảo vệ bổ sung:**
- YouTube `controls: 0` + `disablekb: 1` — ẩn toàn bộ controls YouTube
- CSS overlay `pointer-events: none` bao phủ vùng video — chặn click vào progress bar
- `user-select: none` toàn trang — chặn inspect/copy

### B. Dual-Engine (File:// + HTTPS)

**Vấn đề:** YouTube Embed lỗi 153 khi mở từ `file://` protocol (thiếu HTTP Referer).

**Giải pháp — Dual-Engine:**
```javascript
const isFileProtocol = window.location.protocol === 'file:';

const PlayerEngine = {
  init() {
    if (isFileProtocol) {
      // Dùng video MP4 local
      setupLocalVideoPlayer();
    } else {
      // Dùng YouTube IFrame API
      setupYouTubePlayer();
    }
  }
};
```

→ Khi GV mở từ máy tính (file://): dùng MP4 local.  
→ Khi HS mở từ Netlify (https://): dùng YouTube.

### C. Audio FX (Web Audio API — không cần file âm thanh)

```javascript
const AudioFX = {
  // Âm chúc mừng (đúng)
  playSuccess() { /* Chord C→E→G bằng oscillator */ },
  // Âm sai (tiếng rè giảm dần)
  playWrong() { /* Sawtooth 220Hz→140Hz */ },
  // Âm cảnh báo (tua nhanh)
  playWarning() { /* Square wave 350→280Hz */ }
};
```

### D. Phản hồi Tức Thì & Cơ Chế Vượt Trạm Đến Khi Đúng (Mastery Gate)

**Luồng chung cho trọn bộ 10 dạng (`mcq`, `tf`, `fill`, `drag`, `tf_group`, `multi`, `match`, `order`, `cloze`, `classify`):**
1. Học sinh chọn hoặc nhập đáp án → hệ thống chấm tức thì.
2. **Nếu SAI:**
   - Đổi màu đỏ (`#ef4444`) + hiệu ứng rung `shake` + âm báo sai.
   - **TUYỆT ĐỐI KHÔNG hiện hộp `💡 Hướng dẫn & Giải thích`** (`hideExplanation()`) để không lộ đáp án.
   - Hiện nổi bật nút **`⏪ Xem lại 30s bài giảng`** để học sinh ôn lại đoạn vừa giảng và tự làm lại đến khi đúng.
   - Riêng dạng **Đúng/Sai (`tf`)**: Khóa phương án vừa chọn sai và đếm ngược **3 giây suy ngẫm** (`⏳ 3s → 2s → 1s`) trên phương án còn lại trước khi mở lại (chống bấm bừa 2 nút liên tiếp trong 0.5 giây).
3. **CHỈ khi trả lời ĐÚNG:**
   - Đổi màu xanh lá (`#10b981`) + âm chúc mừng + pháo giấy Confetti.
   - **Mở hộp `💡 Hướng dẫn & Giải thích`** (`showExplanation(cp.explanation)`) để củng cố bản chất kiến thức.
   - Cộng trọn **`+1 điểm` (1 câu hoàn thành)** và hiện nút **`Tiếp tục bài học ▶️ (6s)`** đếm ngược tự phát tiếp video.

### E. Google Sheets Sync

**Sync xảy ra tại 3 thời điểm:**
- Khi HS điền tên + lớp và bắt đầu (ghi trạng thái "Vừa vào lớp")
- Sau mỗi câu trả lời đúng (cập nhật điểm + trạng thái)
- Khi HS hoàn thành tất cả câu hỏi (ghi "ĐÃ HOÀN THÀNH")

**Payload gửi lên Apps Script:**
```javascript
{
  timestamp: "29/10/2026, 14:30:00",
  studentName: "Nguyễn Văn An",
  studentClass: "6C",
  score: 3,
  totalQuestions: 7,
  status: "🟡 Đang học (Đã hoàn thành Trạm 3/7)",
  lesson: "Bài 6: Lũy thừa với số mũ tự nhiên (Toán 6)",
  details: "{\"1\":{\"correct\":true,...}}"
}
```

**Dùng `mode: 'no-cors'`** — không cần CORS header phía Apps Script, nhưng không đọc được response body (dùng `.then()` riêng cho màn hình hoàn thành).

---

## 🐛 BẢNG LỖI & CÁCH SỬA

| Lỗi | Nguyên nhân | Cách sửa |
|-----|-------------|----------|
| **YouTube Error 153** | Mở từ `file://` protocol, thiếu HTTP Referer | Dùng Dual-Engine: local MP4 nếu `file://`, YouTube nếu `https://` |
| **Netlify 404 Not Found** | Upload file lẻ (tên không phải `index.html`) | Tạo thư mục + đặt file là `index.html` → kéo cả thư mục vào Netlify |
| **File HTML tiếng Việt bị lỗi** | Ghi file không đúng encoding UTF-8 | Dùng Python: `open(path, 'w', encoding='utf-8')` |
| **Apps Script không cập nhật** | Code mới chưa tạo phiên bản mới | `Triển khai → Quản lý triển khai → Sửa → Phiên bản mới → Triển khai` |
| **Học sinh tua được video** | Controls YouTube hiện ra | Kiểm tra `controls: 0, disablekb: 1` trong `playerVars` |
| **Không ghi vào Sheets** | Sai SCRIPT_WEB_APP_URL hoặc quyền truy cập Apps Script | Kiểm tra URL; đảm bảo deploy với "Mọi người" có quyền truy cập |
| **Âm thanh không phát** | Browser block autoplay audio | Bình thường — âm thanh chỉ phát sau khi HS tương tác lần đầu (Web Audio API constraint) |

---

## 📐 TEMPLATE HTML CỐT LÕI — PHẦN CẤU HÌNH (THAY THẾ)

```html
<!-- === THAY ĐỔI 3 HẰNG SỐ NÀY ============================= -->
<script>
  const SCRIPT_WEB_APP_URL = 'PASTE_URL_APPS_SCRIPT_WEB_APP_O_DAY';
  // Ví dụ: 'https://script.google.com/macros/s/AKfycbw.../exec'

  const YOUTUBE_VIDEO_ID = 'VIDEO_ID_YOUTUBE';
  // Ví dụ: 'EaYtq5u1Wzw' (lấy từ youtu.be/EaYtq5u1Wzw)

  const LOCAL_VIDEO_PATH = './ten_file_video.mp4';
  // File MP4 đặt cùng thư mục với index.html (dùng khi mở file://)

  // === THAY ĐỔI MẢng checkpoints[] ===========================
  const checkpoints = [
    // Câu 1 — Trắc nghiệm MCQ
    {
      id: 1, time: 190, type: 'mcq',
      question: 'Câu hỏi trắc nghiệm...',
      options: ['A. ...', 'B. ...', 'C. ...', 'D. ...'],
      correct: 1,  // 0=A, 1=B, 2=C, 3=D
      explanation: 'Giải thích...'
    },
    // Câu 2 — Đúng/Sai
    {
      id: 2, time: 320, type: 'tf',
      question: 'Khẳng định ĐÚNG hay SAI: "..."',
      correct: false,  // true=ĐÚNG, false=SAI
      explanation: 'Giải thích...'
    },
    // Câu 3 — Điền số
    {
      id: 3, time: 445, type: 'fill',
      question: 'Điền kết quả vào ô:',
      correct: '7',  // String, so sánh sau khi trim()
      explanation: 'Giải thích...'
    },
    // Thêm các câu tiếp theo tương tự...
  ];

  const TOTAL_QUESTIONS = checkpoints.length; // Tự động tính
  const LESSON_NAME = 'Tên bài học đầy đủ';   // Hiện trong báo cáo Sheets
  const LOCAL_STORAGE_KEY = 'nls_mon_lop';     // Key lưu tên HS (duy nhất mỗi bài)
</script>
<!-- === KẾT THÚC PHẦN CẤU HÌNH =============================== -->
```

> **📁 File HTML đầy đủ mẫu** (đã hoạt động thực tế với Toán 6 Bài 6):  
> Xem tại: `C:\Users\admin\Downloads\Video_Tuong_Tac_Toan6_YouTube_GoogleSheets.html`  
> Hoặc artifact: `Video_Tuong_Tac_Toan6_YouTube_GoogleSheets.html` trong conversation hiện tại.

---

## 📊 XEM KẾT QUẢ HỌC SINH TRÊN GOOGLE SHEETS

Giáo viên mở Google Sheets đã cung cấp → Tab `Dữ liệu học sinh`:

| Cột | Nội dung |
|-----|----------|
| A | Thời gian vào học (tự động) |
| B | Họ và tên học sinh |
| C | Lớp |
| D | Điểm (số câu đúng) |
| E | Tổng số câu |
| F | Trạng thái (`🟡 Đang học` / `🟢 ĐÃ HOÀN THÀNH`) |
| G | Tên bài học |
| H | Chi tiết từng câu (JSON) |

> 💡 **Mẹo:** Dùng **Google Sheets Filter** cột F để lọc HS đã hoàn thành vs. chưa hoàn thành.  
> Dùng **Conditional Formatting** để tô màu ô điểm (xanh = cao, đỏ = thấp).

---

## 🔗 TÀI NGUYÊN & THÔNG TIN KỸ THUẬT

- **CDN KaTeX** (render công thức toán trong câu hỏi): `https://cdn.jsdelivr.net/npm/katex@0.16.8/dist/katex.min.js`
- **CDN Canvas-Confetti** (hiệu ứng pháo bông khi đúng): `https://cdn.jsdelivr.net/npm/canvas-confetti@1.6.0/dist/confetti.browser.min.js`
- **YouTube IFrame API**: `https://www.youtube.com/iframe_api`
- **Netlify Drop** (deploy miễn phí): `https://app.netlify.com`
- **Google Apps Script**: Trong Google Sheets → `Tiện ích mở rộng` → `Apps Script`

---

*Tính năng này được tổng hợp từ thực tế sản phẩm Video Tương Tác Toán 6 Bài 6 — Lũy thừa với số mũ tự nhiên, do GV Nguyễn Thiện (THCS Ứng Hòe) triển khai thực tế ngày 29/10/2026.*


### H. Tối Ưu Hóa Trải Nghiệm Trên Điện Thoại (Mobile First)

- **Chiếm trọn màn hình khi hiện câu hỏi (Viewport Take-over):** Trên điện thoại di động (chiều ngang hẹp), khung câu hỏi tự động phóng to toàn màn hình (`position: fixed; width: 100vw; height: 100vh`), không bị bó hẹp trong khung video 200px.
- **Vùng chạm chuẩn Touch Target:** Các nút đáp án có chiều cao tối thiểu 48px, padding rộng rãi, chống bấm nhầm ngón tay.
- **Chống phóng to màn hình iOS Safari:** Cỡ chữ trong ô nhập số tự động gán `16px` để bàn phím bật lên không làm co giật trang web.

### I. Đổi Tên & Lớp Học Sinh Trực Tiếp (Switch / Change Student)

- Nút tên học sinh trên thanh tiêu đề: `👤 Tên (Lớp) ✏️ Đổi`.
- Bấm vào bất kỳ lúc nào để:
  1. **Sửa lại tên/lớp:** Khi học sinh gõ nhầm (ví dụ từ `6A` sang `6B`) $\to$ Dữ liệu Google Sheets tự động chuyển học sinh sang tab lớp mới!
  2. **Đổi sang học sinh khác:** Khi anh/chị/em trong nhà dùng chung 1 chiếc điện thoại $\to$ Chọn *"Đây là học sinh khác"* để bắt đầu lượt học mới từ đầu (điểm số và trạm giải reset về 0 cho học sinh mới).


### J. Tiêu Chuẩn Hoàn Thành Bài Học (Mastery Gate & Chuẩn Đạt ≥ 80%)

- **Quy tắc Vượt trạm công bằng & sư phạm:**
  - Học sinh **bắt buộc phải tự trả lời ĐÚNG mới vượt qua được từng trạm câu hỏi** (khi sai không hiện giải thích, có nút `⏪ Xem lại 30s bài giảng` để nghe lại và tự sửa cho đến khi đúng).
  - Mỗi trạm câu hỏi sau khi học sinh tự trả lời **ĐÚNG** được ghi nhận **trọn vẹn `+1 điểm` (1 câu hoàn thành)** — không cắt giảm xuống `0.5đ` hay `0đ`.
  - Đồng thời, hệ thống vẫn lưu lại chính xác số lần thử sai (`wrongCount`) và thống kê **số câu trả lời đúng ngay lần đầu tiên** trên màn hình tổng kết cũng như cột Chi tiết Google Sheets để Thầy Cô phân hóa năng lực học sinh.
- **Phân loại kết quả cuối bài:**
  - **Học hết video và vượt qua ≥ 80% số trạm (ví dụ 7/7 trạm = 100% ≥ 80%):**
    - Giao diện: Vòng tròn điểm xanh lá, bắn pháo hoa Confetti, công nhận hoàn thành bài học kèm thống kê số câu đúng ngay lần đầu.
    - Sổ điểm Google Sheets: `🟢 ĐÃ HOÀN THÀNH (ĐẠT: 7/7 - 100%)` $\to$ Mọi học sinh kiên trì học hết video đều chắc chắn Hoàn thành bài học, không bị kẹt điểm dưới 80%.
  - **Học dở giữa chừng / chưa vượt đủ 80% số trạm:**
    - Sổ điểm Google Sheets giữ trạng thái `🟡 Đang học (Đã vượt Trạm X/N)` (hoặc `🔴 CHƯA ĐẠT` kèm nút **🎯 Ôn & làm lại câu chưa đạt** nếu nhảy tới cuối bài khi chưa làm đủ 80% số trạm).


### K. Công Cụ Sinh Tự Động Bằng Python: `scripts/interactive_video_builder.py`

Hệ thống cung cấp sẵn script Python để tự động ráp template và xuất file HTML / thư mục Netlify chỉ với 1 hàm gọi:

```python
from scripts.interactive_video_builder import build_interactive_video_html, package_netlify_folder

# 1. Cấu hình bài học
checkpoints = [
    {
        "id": 1, "time": 190, "type": "mcq",
        "question": "Cho lũy thừa 7⁴. Cơ số và số mũ là?",
        "options": ["A. 4 và 7", "B. 7 và 4", "C. 7 và 28", "D. 28 và 7"],
        "correct": 1,
        "explanation": "Trong aⁿ, a là cơ số và n là số mũ."
    },
    # ... các trạm tiếp theo
]

# 2. Sinh file HTML và đóng gói thư mục Netlify
html = build_interactive_video_html(
    lesson_title="Bài 6: Lũy thừa với số mũ tự nhiên",
    subject_grade="Toán 6",
    teacher_name="Nguyễn Thiện (THCS Ứng Hòe)",
    youtube_id="EaYtq5u1Wzw",
    apps_script_url="https://script.google.com/macros/s/.../exec",
    checkpoints=checkpoints,
    passing_threshold_pct=80,      # Tiêu chuẩn hoàn thành >= 80%
    teacher_password="123456",     # Mật mã mở khóa duyệt bài Thầy Cô
    output_html_path="dist/index.html"
)

# 3. Kéo thả thư mục 'dist' vào app.netlify.com là xong!
```


### L. Bộ Kiểm Định Chất Lượng Tự Động (Future-Proof QA Gate): `validate_checkpoints()`

Để bảo đảm **100% các video bài giảng tạo mới trong tương lai** đều chạy mượt mà, học sinh trả lời trôi chảy, không bao giờ gặp lỗi kẹt video hay lỗi biến mất chữ, hệ thống tích hợp sẵn cổng kiểm định chất lượng tự động:

1. **Tự động sắp xếp tuyến tính:** Tự động sắp xếp lại các trạm theo thứ tự thời gian tăng dần, đánh số `Trạm 1, Trạm 2, Trạm 3...` chuẩn xác kể cả khi người dùng nhập lộn xộn.
2. **Kiểm tra tính hợp lệ của trọn bộ 10 dạng câu hỏi (`validate_checkpoints()`):**
   - **MCQ (`mcq`):** Bắt buộc số phương án $\ge 2$, chỉ số `correct` hợp lệ.
   - **Đúng / Sai đơn (`tf`) & Đa mệnh đề a-b-c-d (`tf_group`):** Tự động chuẩn hóa nhãn `a), b), c), d)` và giá trị Boolean chuẩn (`true`/`false`).
   - **Chọn nhiều đáp án (`multi`):** Kiểm tra mảng chỉ số đáp án đúng `correct` (tự động sắp xếp & khử trùng).
   - **Điền số (`fill`) & Điền khuyết nhiều chỗ trống (`cloze`):** Hỗ trợ cả ngân hàng từ gợi ý `wordBank` lẫn gõ trực tiếp; tự động hàn biên công thức KaTeX `$...$` quanh các ô trống `{{1}}`, `{{2}}`.
   - **Ghép thẻ (`drag`), Nối cặp 2 cột (`match`), Sắp xếp thứ tự (`order`), Phân loại nhóm (`classify`):** Kiểm tra đầy đủ số cặp, thứ tự chuẩn (tự động xáo trộn khi hiển thị) và chỉ số nhóm hợp lệ.
3. **Cảnh báo nhịp độ sư phạm (Pacing Check):** Cảnh báo nếu 2 câu hỏi quá sát nhau ($< 45	ext{s}$) gây ức chế ngắt quãng, hoặc quá thưa ($> 300	ext{s}$) khiến học sinh xem thụ động.
4. **Kế thừa Master Template:** Mọi bài giảng mới đều được sinh từ [`templates/video_tuong_tac_template.html`](../templates/video_tuong_tac_template.html) đã được kiểm thử thực tế và tích hợp trọn vẹn toàn bộ các bản vá lỗi (chống tua, tự nhớ tiến độ, đổi tên học sinh, chuẩn đạt 80%, di động tràn màn hình).

---

## 🐛 M. Lỗi Đã Biết & Đã Vá (Bug Tracker)

> Ghi lại để tránh tái phát khi tạo video mới. **Master Template đã được vá toàn bộ**.

| # | Dạng câu hỏi / Tính năng | Triệu chứng | Nguyên nhân gốc | Trạng thái |
|---|---|---|---|---|
| 1 | **Điền số (`fill`)** | Chữ học sinh gõ biến mất ngay khi nhập | `startMonitoring()` chạy 250ms gọi `pauseAndOpenQuiz()` → re-render `cArea.innerHTML` xóa text đang gõ | ✅ Đã vá: thêm guard `isQuizCurrentlyOpen()` ở đầu monitoring loop + tự động nhận diện `inputmode` (`numeric`/`decimal`/`text`) hỗ trợ số âm `-5` và thập phân `3,5 = 3.5` |
| 2 | **Đúng/Sai (`tf`)** | Sau khi chọn đáp án: phát âm thanh nhưng video kẹt cứng, không hiện nút Tiếp tục | (1) ID button bị lệch: HTML tạo `id="tf-true"/"tf-false"` nhưng JS tìm `id="tf-btn-true"/"tf-btn-false"` → `null` → JS crash ngay sau âm thanh; (2) Chấm 1-chạm dứt điểm cho câu 2 lựa chọn để luôn hiện nút `Tiếp tục bài học ▶️` ngay lập tức (dù chọn Đúng hay Sai) | ✅ Đã vá: đồng bộ `tf-btn-true` / `tf-btn-false` + `tf-badge-*`, chấm 1-chạm luôn hiện nút Tiếp tục & tự phát tiếp |
| 3 | **Trắc nghiệm (`mcq`)** | Chạm đúp trên điện thoại làm mất oan lượt 2; bất đẳng thức `<a` làm vỡ HTML | Nút chọn sai lần 1 chưa bị khóa `disabled`; chuỗi phương án chưa escape `<` `>` trước khi gán `innerHTML` | ✅ Đã vá: khóa nút vừa chọn sai lần 1 + `escapeHtml()` + tự động render công thức Toán KaTeX |
| 4 | **Chạm / Ghép thẻ (`drag`)** | Video mới dùng dạng `drag` bị treo khung câu hỏi | `validate_checkpoints()` cho phép `drag` nhưng HTML template thiếu nhánh render & `handleInstantDrag()` | ✅ Đã vá: tích hợp đầy đủ UI chạm/ghép thẻ trên điện thoại & máy tính + chấm 2 lượt + tự phát tiếp |
| 5 | **Đổi tên/lớp & Auto-Resume** | Bấm "Lưu thông tin mới" không đóng modal; tự lưu tiến độ lỗi ngầm | `saveStudentProgressLocally()` gọi `PlayerEngine.getCurrentTime()` (chỉ có `getTime()`) gây `TypeError` | ✅ Đã vá: bổ sung alias `getCurrentTime()`, bọc `safeStorage*` chống lỗi Safari ẩn danh/Zalo WebView, tách key lưu tiến độ riêng theo từng `YOUTUBE_VIDEO_ID` |
| 6 | **YouTube chạy ngầm & Di động** | YouTube tự chạy ngầm sau khi mở câu hỏi; nút Tiếp tục bị che bởi thanh điều hướng di động | `ytPlayer.seekTo()` sau `pauseVideo()` kích hoạt buffer & auto-play; CSS mobile dùng sai tên class cũ và thiếu `100dvh` | ✅ Đã vá: chặn tuyệt đối phát ngầm trong `onStateChange` khi quiz đang mở; chuẩn hóa CSS `100dvh`/`92dvh` ghim cố định nút Tiếp tục |
| 7 | **Lộ giải thích khi sai & kẹt dưới 80% điểm** | Học sinh trả lời sai lần 1 đã hiện luôn `💡 Giải thích` (lộ đáp án); nếu trừ xuống `0.5đ`/`0đ` thì học sinh làm hết bài vẫn dễ dưới 80% không hoàn thành được bài | Gọi `showExplanation()` ngay ở nhánh `else` (trả lời sai) và cắt điểm khi thử lại | ✅ Đã vá chuẩn **Mastery Gate (v6.3.3)**: **Khi trả lời SAI tuyệt đối KHÔNG hiện Giải thích** — yêu cầu xem lại 30s video và tự làm lại đến khi **ĐÚNG** mới hiện `💡 Giải thích` + cộng trọn `+1đ` (1 câu hoàn thành) → ai học hết video & vượt đủ các trạm đều chắc chắn Hoàn thành (≥ 80%), đồng thời vẫn lưu thống kê số câu đúng ngay lần đầu cho Thầy Cô |
| 8 | **Hộp thoại Thầy Cô bị trôi xuống đáy trang** | Bấm nút `⚙️ Thầy Cô` hộp thoại hiện ở góc dưới cùng bên trái trang web; banner lặp 2 icon `❌ ❌` | Thiếu CSS `.modal-overlay` (`position: fixed; inset: 0`) trong `<style>`; chuỗi thông báo chứa sẵn emoji trùng với `#feedbackIcon` | ✅ Đã vá: thêm CSS `.modal-overlay` / `.modal-card` căn giữa màn hình + tự động lọc sạch emoji lặp đầu câu |
| 9 | **Google Sheets** | Nhiều hàng trùng tên học sinh; tổng số câu bị cố định `/7` cho bài khác | Race condition khi POST song song; hằng số `/7` & tên bài bị hardcode | ✅ Đã vá: thêm `LockService` trong Apps Script V4 + tự động hóa 100% theo `checkpoints.length` và `LESSON_TITLE` |

### ⚠️ Quy tắc Sư phạm Bắt buộc (Mastery Gate v6.3.3):

1. **TUYỆT ĐỐI KHÔNG hiện `💡 Hướng dẫn & Giải thích` khi học sinh trả lời SAI** (gọi `hideExplanation()`). Chỉ hiện thông báo chưa chính xác + nút **`⏪ Xem lại 30s bài giảng`** để học sinh tự suy nghĩ làm lại.
2. **Bắt buộc trả lời ĐÚNG mới qua trạm:** Học sinh phải tự chọn/nhập ra đáp án **ĐÚNG** thì hệ thống mới mở hộp **`💡 Hướng dẫn & Giải thích`**, cộng trọn **`+1 điểm` (1 câu hoàn thành)** và hiện nút **`Tiếp tục bài học ▶️ (6s)`**.
3. **Ở câu Đúng/Sai (`tf`):** ID nút bắt buộc là `id="tf-btn-true"` và `id="tf-btn-false"`. Khi chọn sai, ẩn giải thích, hiện nút `⏪ Xem lại 30s bài giảng` và khóa nút còn lại **3 giây suy ngẫm** trước khi cho chọn lại (chống bấm bừa 2 nút liên tiếp trong 0.5s).

### ✅ Checklist kiểm tra sau khi tạo video mới:

- [ ] Câu MCQ / Điền số / Ghép thẻ: Chọn hoặc nhập **SAI** → rung + banner đỏ (không lặp `❌ ❌`) + **KHÔNG hiện hộp Giải thích** + hiện nút `⏪ Xem lại 30s bài giảng`
- [ ] Câu Đúng/Sai: Chọn **SAI** → **KHÔNG hiện Giải thích** + đếm ngược 3s suy ngẫm trên nút còn lại + hiện nút `⏪ Xem lại 30s bài giảng`
- [ ] Tất cả 10 dạng: Khi trả lời **ĐÚNG 100%** → màu xanh + âm thanh + **LÚC NÀY MỚI HIỆN hộp `💡 Giải thích`** + cộng trọn `+1đ` + hiện nút `Tiếp tục bài học ▶️ (6s)`
- [ ] Câu Điền số: Gõ số → chữ **KHÔNG biến mất** khi đang gõ
- [ ] Hộp thoại `⚙️ Thầy Cô` và `✏️ Đổi tên/lớp`: Hiện nổi chính giữa màn hình (`position: fixed`), lưu và đóng mượt mà
- [ ] Hoàn thành bài học: Vượt qua các trạm và xem hết video → đạt `100% (≥ 80%)` Hoàn thành bài, ghi nhận cả số câu đúng ngay lần đầu lên màn hình tổng kết & Google Sheets
