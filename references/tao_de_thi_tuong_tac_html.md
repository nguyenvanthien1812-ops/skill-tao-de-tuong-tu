# 📘 QUY CHUẨN KỸ THUẬT & QUY TRÌNH TẠO ĐỀ THI TƯƠNG TÁC DẠNG HTML (CHUẨN GDPT 2018)

> **Tài liệu tham chiếu nội bộ thuộc Skill `tao-de-toan-tuong-tu`**  
> Quy chuẩn tạo Đề thi / Bài tập tương tác dạng file `.html` đơn lẻ (Single-page Standalone HTML) chạy 100% offline, chuẩn công thức MathJax/KaTeX, hình vẽ SVG Vector sắc nét, chấm điểm tự động chuẩn Bộ GD&ĐT 2018 và tích hợp lưu điểm vào Google Sheets.

---

## 🌟 1. TỔNG QUAN VỀ 2 PHONG CÁCH ĐỀ TƯƠNG TÁC HTML

Dựa trên phân tích mã nguồn thực tế từ các mẫu khảo thí tiêu biểu (Mẫu Đề kiểm tra Toán 12 Mã 323 và Mẫu Đề tương tác số 1 & 2 của Hội Tuyền Lửa), hệ thống chuẩn hóa thành **2 Phong cách Độc lập**:

| Tiêu chí | 🅰️ Phong cách 1: "Thi & Kiểm tra Online" (Mẫu Đề 323) | 🅱️ Phong cách 2: "Bài giảng & Ôn tập Tương tác" (Mẫu Hội Tuyền Lửa) |
| :--- | :--- | :--- |
| **Mục đích sư phạm** | Tổ chức kiểm tra 15p, 1 tiết, thi học kỳ, thi thử tốt nghiệp THPT, giao bài về nhà tính điểm nghiêm túc. | Giáo viên chiếu Smart TV / Bảng tương tác chữa đề trên lớp; hoặc học sinh tự học, tự ôn luyện tại nhà. |
| **Giao diện & Cấu trúc** | Clean Modern SPA, tinh gọn, thanh lịch. Tách bạch khối dữ liệu `EXAM_DATA` (JSON) và giao diện. | EdTech Interactive Platform, thiết kế nguyên khối (Monolithic), chia đôi cột đề & hình vẽ. |
| **Hiển thị Công thức** | **MathJax 3** (`tex-mml-chtml.js`): Công thức chuẩn LaTeX sắc nét, mượt mà trên mọi kích cỡ màn hình. | **KaTeX / CSS Typography** (`.m`, `.dmath`, `.fr`, `.rad`): Siêu nhẹ, có bản tĩnh fallback mở mượt trong Zalo. |
| **Hình vẽ & Đồ thị** | Mã hóa trực tiếp dạng **SVG Vector** hoặc Base64 nhúng trong file, không sợ mất liên kết ảnh. | **SVG Vector** tích hợp ngay cạnh câu hỏi, hỗ trợ nhúng khung 3D xoay và JSXGraph. |
| **Công cụ tương tác** | • Đồng hồ đếm ngược HUD tự thu bài.<br>• Ma trận câu hỏi (Nav Grid) đổi màu.<br>• Nộp bài xong mới mở Lời giải chi tiết. | • **Bảng trắng nháp tay (Whiteboard canvas)** vẽ trực tiếp.<br>• **Cây bút vẽ lời giải (Solution Pen bar)** để giảng bài.<br>• Nút chuyển chế độ Sáng / Tối (**Dark Mode**).<br>• Nút xem gợi ý và kiểm tra đáp án từng câu. |
| **Thuật toán Chấm điểm** | **Chuẩn GDPT 2018 (10,0 điểm)**:<br>• Phần I: 12 câu TN (0,25đ/câu = 3,0đ)<br>• Phần II: 4 câu Đúng/Sai lũy tiến 0,1 - 0,25 - 0,5 - 1,0đ (= 4,0đ)<br>• Phần III: 6 câu Trả lời ngắn (0,5đ/câu = 3,0đ). | Chấm điểm tức thời từng câu, kiểm tra kết quả ngay khi làm hoặc tổng kết toàn bài. |

---

## 🎯 2. KỊCH BẢN DẪN DẮT SƯ PHẠM 4 GIAI ĐOẠN (PROGRESSIVE DISCLOSURE)

Để giáo viên không bị ngợp thông tin kỹ thuật, Agent **BẮT BUỘC** tuân thủ quy trình dẫn dắt 4 giai đoạn:

### 🟢 GIAI ĐOẠN 1: KHI GIÁO VIÊN YÊU CẦU TẠO ĐỀ TƯƠNG TÁC
Khi giáo viên nói: *"Tôi muốn tạo ra một đề tương tác dạng HTML"* (hoặc *"tạo đề tương tác"*, *"làm đề tương tác html"*...), Agent phản hồi ngay với nội dung:
1. Xác nhận làm được 100% với chất lượng cao nhất.
2. Giới thiệu rõ ràng **2 Phong cách** kèm **Ưu điểm nổi bật** và **Phù hợp nhất với mục đích gì**.
3. Mời giáo viên chọn phong cách (1 hoặc 2) và gửi file đề thi.

### 🟡 GIAI ĐOẠN 2: KHI GIÁO VIÊN ĐÃ CHỌN PHONG CÁCH
Khi giáo viên chốt phong cách:
1. Agent cung cấp **Câu lệnh mẫu (Prompt)** chuyên biệt của phong cách đó để giáo viên nắm được cấu trúc.
2. Ở cuối câu trả lời, đặt **CÂU GỢI MỞ TINH TẾ**:
   > *💡 **Mẹo nâng cao dành cho Thầy/Cô**: Sau khi học sinh làm bài xong, nếu Thầy/Cô muốn **điểm số, họ tên, lớp và thời gian làm bài của học sinh tự động nhảy thẳng về bảng tính Google Sheets của mình** (giống hệt Google Forms để tiện theo dõi và vào sổ điểm), Thầy/Cô chỉ cần nhắn: **"Tôi muốn lưu điểm vào Google Sheets"**. Tôi sẽ hướng dẫn Thầy/Cô thiết lập trong đúng 1 phút và tạo sẵn **Câu lệnh Tổng Hợp Trọn Gói** làm từ A đến Z nhé!*

### 🔴 GIAI ĐOẠN 3: KHI GIÁO VIÊN ĐỒNG Ý LƯU ĐIỂM GOOGLE SHEETS
Khi giáo viên phản hồi *"Có"* hoặc *"Tôi muốn lưu điểm vào Google Sheets"*:
1. Cung cấp hướng dẫn **1 phút** tạo Google Sheets và dán mã Google Apps Script `doPost(e)` + triển khai Web App (`Anyone`).
2. Cung cấp **Câu lệnh Tổng Hợp Trọn Gói (All-in-One Prompt)** đã có sẵn chỗ dán link Web App (bắt buộc xuất file chuẩn mobile qua `interactive_exam_builder.py` kèm thư mục `Web_<Ten_De>/index.html`).
3. **Đặt tiếp CÂU GỢI Ý HOÀN THIỆN LINK TRÊN GITHUB PAGES NGAY SAU BƯỚC TẠO GOOGLE SHEETS:**
   - Giải thích rõ: nếu chỉ gửi trực tiếp file `.html` vào nhóm Zalo, học sinh dùng **iPhone/iPad** sẽ bị iOS QuickLook khóa JavaScript (chỉ xem được đề, không bấm chọn đáp án hay nộp bài được).
   - Mời giáo viên nhắn **"Hướng dẫn tôi đưa đề lên GitHub"** (hoặc triển khai tự động nếu máy có công cụ) ngay sau khi tạo xong bảng Google Sheets & file HTML để lấy **đường link web `https://...github.io/...` vĩnh viễn**, giúp công thức toán hiển thị đẹp chuẩn KaTeX + SVG và 100% học sinh iPhone/Android bấm làm bài gửi điểm về Google Sheets mượt mà.

### 🟣 GIAI ĐOẠN 4: KHI GIÁO VIÊN TẠO XONG BẢNG GOOGLE SHEETS VÀ ĐƯA ĐỀ LÊN GITHUB PAGES
Khi giáo viên hoàn tất tạo Google Sheets (đã gắn link Web App vào file HTML) hoặc nhắn *"Tôi muốn đưa đề lên GitHub"*:
1. Nhắc kiểm tra lại 2 điều kiện trước khi upload:
   - File HTML đã gắn link `/exec` của Google Sheets (và được tạo bằng `interactive_exam_builder.py` để tối ưu màn hình dọc điện thoại, công thức KaTeX 0.16 + Pure-CSS Math `0ms`, chữ `>= 16px`, hình SVG tự co giãn, không tràn ngang).
   - File tải lên đặt tên là **`index.html`** (sử dụng ngay `Web_<Ten_De>/index.html`) để tạo đường link gốc ngắn đẹp nhất.
2. Cung cấp hướng dẫn **6 bước trực quan bằng chuột trên github.com** (không cần cài phần mềm hay gõ dòng lệnh):
   - Bước 1: Đăng nhập [github.com](https://github.com) $\rightarrow$ bấm `+` $\rightarrow$ **New repository**.
   - Bước 2: Đặt tên repo viết liền không dấu (VD: `kho-de-toan-10`), chọn **Public**, bấm **Create repository**.
   - Bước 3: Bấm **uploading an existing file** (hoặc **Add file → Upload files**) $\rightarrow$ kéo thả file `index.html` vào $\rightarrow$ bấm **Commit changes**.
   - Bước 4: Vào **Settings → Pages** $\rightarrow$ tại mục *Branch*, chọn **`main`** (`/ (root)`) $\rightarrow$ bấm **Save**.
   - Bước 5: Đợi 30–60 giây rồi F5 lại trang **Settings → Pages** để copy link `https://<ten-github>.github.io/<ten-repo>/` gửi thẳng cho học sinh qua Zalo/Messenger.
   - Bước 6 *(Mẹo cho cả năm học)*: Các đề tiếp theo chỉ cần tải lên **cùng 1 kho chứa cũ** với tên `de-2.html`, `de-3.html`... là có ngay link `.../de-2.html` mà không phải tạo repo hay bật lại Pages.
3. Gửi kèm nhắc kiểm tra lại trên điện thoại (mở link bằng Zalo trên iPhone/Android xem công thức, bấm thử 1 câu và nộp kiểm tra điểm về Google Sheets).

---

## 💻 3. MÃ NGUỒN GOOGLE APPS SCRIPT WEB APP (CHUẨN LƯU ĐIỂM)

Đoạn mã Google Apps Script sau đây được tối ưu hóa 100% cho Google Sheets, tự động khởi tạo hàng tiêu đề khi bảng còn trống, xử lý UTF-8 tiếng Việt hoàn hảo, và ghi nhận chi tiết bài làm:

```javascript
function doPost(e) {
  try {
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
    // Tự động tạo hàng tiêu đề nếu bảng tính đang trống
    if (sheet.getLastRow() === 0) {
      sheet.appendRow([
        "Thời gian nộp", 
        "Họ và tên", 
        "Lớp", 
        "Điểm tổng", 
        "Điểm Phần I", 
        "Điểm Phần II", 
        "Điểm Phần III", 
        "Thời gian làm bài", 
        "Chi tiết làm bài"
      ]);
      sheet.getRange(1, 1, 1, 9).setFontWeight("bold").setBackground("#d9ead3");
    }
    
    // Đọc dữ liệu JSON gửi từ file HTML
    var data = JSON.parse(e.postData.contents);
    sheet.appendRow([
      new Date().toLocaleString("vi-VN"),
      data.studentName || "",
      data.studentClass || "",
      data.totalScore !== undefined ? data.totalScore : 0,
      data.part1Score !== undefined ? data.part1Score : 0,
      data.part2Score !== undefined ? data.part2Score : 0,
      data.part3Score !== undefined ? data.part3Score : 0,
      data.timeSpent || "",
      JSON.stringify(data.answers || {})
    ]);
    
    return ContentService.createTextOutput(JSON.stringify({result: "success"}))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (error) {
    return ContentService.createTextOutput(JSON.stringify({result: "error", error: error.toString()}))
      .setMimeType(ContentService.MimeType.JSON);
  }
}
```

### Hướng dẫn triển khai (Deploy):
1. Mở [sheets.new](https://sheets.new) $\rightarrow$ Vào **Tiện ích mở rộng (Extensions)** $\rightarrow$ **Apps Script**.
2. Dán mã trên vào và bấm **Lưu (Save)**.
3. Bấm **Triển khai (Deploy)** $\rightarrow$ **Quản lý việc triển khai mới (New deployment)**.
4. Chọn loại: **Ứng dụng web (Web app)**.
   * *Thực thi dưới dạng*: **Tôi (My account)**.
   * *Ai có quyền truy cập*: **Bất kỳ ai (Anyone)** *(Bắt buộc chọn Anyone để học sinh không cần đăng nhập Google vẫn gửi được điểm)*.
5. Bấm **Triển khai** $\rightarrow$ Cấp quyền (Allow) $\rightarrow$ Copy đường link Web App (`https://script.google.com/macros/s/.../exec`).

---

## 📐 4. THUẬT TOÁN CHẤM ĐIỂM CHUẨN QUY CHẾ BỘ GD&ĐT (GDPT 2018)

Trong JavaScript của file HTML, thuật toán chấm điểm phải tuân thủ nghiêm ngặt:

```javascript
// 1. Chấm Phần I: Trắc nghiệm 4 lựa chọn (0.25đ / câu đúng)
let part1Score = 0;
examData.part1.forEach((q, idx) => {
  if (userAnswers.part1[idx] === q.correctAnswer) {
    part1Score += 0.25;
  }
});

// 2. Chấm Phần II: Đúng/Sai 4 ý (Thang điểm lũy tiến quy chế Bộ GD&ĐT)
let part2Score = 0;
examData.part2.forEach((q, idx) => {
  let correctSubCount = 0;
  ['a', 'b', 'c', 'd'].forEach(subKey => {
    if (userAnswers.part2[idx] && userAnswers.part2[idx][subKey] === q.subItems[subKey].correct) {
      correctSubCount++;
    }
  });
  // Barem điểm Bộ GD&ĐT: 1 ý đúng = 0.1đ; 2 ý = 0.25đ; 3 ý = 0.5đ; 4 ý = 1.0đ
  if (correctSubCount === 1) part2Score += 0.1;
  else if (correctSubCount === 2) part2Score += 0.25;
  else if (correctSubCount === 3) part2Score += 0.5;
  else if (correctSubCount === 4) part2Score += 1.0;
});

// 3. Chấm Phần III: Trả lời ngắn (0.5đ / câu đúng)
let part3Score = 0;
examData.part3.forEach((q, idx) => {
  let userAns = (userAnswers.part3[idx] || "").toString().trim().replace(',', '.');
  let isCorrect = false;
  q.acceptedAnswers.forEach(acc => {
    let accNorm = acc.toString().trim().replace(',', '.');
    if (userAns === accNorm) isCorrect = true;
    else if (!isNaN(parseFloat(userAns)) && !isNaN(parseFloat(accNorm))) {
      if (Math.abs(parseFloat(userAns) - parseFloat(accNorm)) < 1e-4) isCorrect = true;
    }
  });
  if (isCorrect) part3Score += 0.5;
});

let totalScore = Math.round((part1Score + part2Score + part3Score) * 100) / 100;
```

---

## 🚀 5. CÔNG CỤ BUILDER CHUẨN HÓA, KIẾN TRÚC TỐI ƯU DI ĐỘNG & PHÂN PHỐI CHO IPHONE/ANDROID

### 5.1 Bắt buộc sinh HTML qua `scripts/interactive_exam_builder.py`
Tuyệt đối **KHÔNG** viết tay mã HTML/JS thô kiểu cũ (để thẻ `<div id="examContainer"></div>` trống đợi JavaScript điền, hay gọi `confirm()`/`alert()` gốc). Mọi đề thi tương tác HTML bắt buộc tạo từ JSON đầu vào thông qua:

```bash
python scripts/interactive_exam_builder.py ^
  --input path/to/exam_data.json ^
  --style 1 ^
  --out D:\Thu_Muc\De_Kiem_Tra.html ^
  --netlify-dir D:\Thu_Muc\Web_De_Kiem_Tra
```
- `--style 1` (`exam_online`): Phong cách Thi & Kiểm tra Online (dùng `templates/de_thi_online_template.html`).
- `--style 2` (`interactive_board`): Phong cách Bài giảng & Ôn tập Hội Tuyền Lửa (dùng `templates/de_tuong_tac_hoi_tuyen_lua_template.html`).

### 5.2 Tại sao kiến trúc mới chạy mượt 100% trên Điện thoại (iPhone & Android)?
1. **Chống mất câu hỏi trong Zalo iPhone / Apple QuickLook (`#static` + `body:not(.js)`)**:
   - Trình xem tệp nhanh của Zalo trên iOS (`QLPreviewController`) **chặn 100% JavaScript**.
   - Bộ builder tự động tạo sẵn khối **Bản đọc tĩnh `#static`** với đầy đủ 100% câu hỏi, hình `<svg>` và công thức **Pure HTML/CSS Math** (`.fr`, `.sq`, `.vec`, `.hat`, `.cases`, `<sup>/<sub>` — không bao giờ lộ chữ LaTeX thô `\frac`), đồng thời **ẩn sạch vỏ tương tác chết** (`body:not(.js) #appInteractive { display: none !important; }`).
2. **Hiển thị công thức `0ms` Offline + tự nâng cấp KaTeX 0.16 Online**:
   - Ngay cả khi mất mạng 4G hoặc Zalo chặn CDN ngoài, Pure-CSS Math vẫn hiển thị rõ đẹp ngay tức thì. Khi có mạng, KaTeX 0.16 tự động nâng cấp đồng bộ.
3. **Zero `alert()` / `confirm()` / `prompt()`**:
   - Mọi thông báo (nhập thiếu tên, xác nhận nộp bài, làm lại, gửi điểm) dùng **Custom HTML Modal** tích hợp — không bao giờ bị Zalo/Messenger WebView nuốt mất hộp thoại khi bấm Nộp bài.
4. **Chuẩn chạm ngón tay cái (Thumb-friendly Mobile UX)**:
   - Input có `font-size >= 16px` (ngăn iOS Safari tự phóng to màn hình khi gõ).
   - Phong cách 1 có **Mobile Bottom Bar** + **Slide-up Drawer Ma trận câu hỏi**; câu Đúng/Sai tự xếp dạng thẻ dọc dễ bấm trên màn hình `< 640px`; câu Trả lời ngắn có sẵn nút bấm nhanh **`[ − ] [ , ] [ / ] [ Xóa ]`**.
   - Auto-save bài làm dở vào `localStorage` (bọc `try/catch` an toàn) và có nút **🔄 Gửi lại điểm** lên Google Sheets nếu mạng yếu.

### 5.3 Cách đưa đề thành ĐƯỜNG LINK WEB (`https://...`) để 100% học sinh iPhone & Android bấm làm trực tiếp (Công thức đẹp + Lưu Google Sheets)
* ⚠️ **Thực tế kỹ thuật trên iPhone (iOS):** Khi giáo viên gửi **tệp `.html` đính kèm** vào nhóm Zalo, iPhone sẽ mở bằng trình xem nhanh QuickLook — Apple **khóa toàn bộ JavaScript** (nên học sinh **chỉ xem được, không bấm làm bài được**) và trong nút Chia sẻ **KHÔNG CÓ** tùy chọn *"Mở bằng Safari"*. Do đó, sau khi tạo xong bảng Google Sheets lưu điểm và xuất file HTML chuẩn di động, bắt buộc chuyển thành **ĐƯỜNG LINK WEB (`https://...`)** để 100% học sinh iPhone lẫn Android chạm link trong Zalo là công thức hiển thị đẹp và làm bài trực tiếp ngay!

Có **4 cách cực dễ** phù hợp cho từng giáo viên (khuyên dùng **GitHub Pages** để lưu trữ vĩnh viễn theo từng lớp/môn):

1. **Cách 1 (Khuyên dùng cho mọi giáo viên sau khi tạo Google Sheets) — GitHub Pages (`https://<ten>.github.io/<repo>/`):**
   * Miễn phí vĩnh viễn, link sạch mang tên thầy/cô, cực kỳ ổn định trên Zalo iPhone/Android, hiển thị công thức KaTeX 0.16 + SVG vector sắc nét, chữ `>= 16px` vừa màn hình điện thoại và tự gửi điểm về Google Sheets.
   * **Thao tác 100% trên web (không cần cài công cụ):** Tạo repo `Public` trên [github.com](https://github.com) $\rightarrow$ kéo thả file `index.html` (trong thư mục `Web_<Ten_De>`, đã gắn sẵn link Apps Script `/exec`) vào **Upload files** $\rightarrow$ **Commit changes** $\rightarrow$ vào **Settings $\rightarrow$ Pages** chọn Branch `main` (`/ (root)`) $\rightarrow$ **Save** $\rightarrow$ chờ 30–60s lấy link `https://...github.io/...` gửi Zalo cho học sinh.
   * Với các đề sau, chỉ cần tải thêm `de-2.html`, `de-3.html`... vào đúng repo cũ là có ngay link `.../de-2.html`.
2. **Cách 2 — Tự động 1-Chạm ngay trên máy có Vercel CLI (`--deploy`):**
   * Chạy `python scripts/interactive_exam_builder.py ... --deploy`.
   * Hệ thống tự đóng gói tạm sạch sẽ (tự chuẩn hóa tên URL tiếng Việt không dấu) đẩy lên Vercel và trả ngay link `https://<ten-de>.vercel.app` để gửi thẳng vào Zalo lớp!
3. **Cách 3 — Kéo thả 5 giây lên Netlify Drop / Tiiny.host:**
   * Mở [app.netlify.com](https://app.netlify.com) (`Projects → Add new project → Deploy manually`) hoặc [tiiny.host](https://tiiny.host), kéo thả thư mục `Web_<Ten_De>` (chứa `index.html`) vào để nhận ngay link web `https://...`.
4. **Cách 4 — Phát thẳng qua chính Google Apps Script (`doGet` + `saveExamScore`):**
   * Không cần tài khoản web ngoài: trong **Apps Script** của bảng tính Google Sheets, bấm `+` tạo thêm tệp HTML tên `DeThi` dán nội dung file `.html` vào; ở `Code.gs` thêm 2 hàm sau:
     ```javascript
     function doGet() {
       return HtmlService.createHtmlOutputFromFile('DeThi')
         .setTitle('Đề kiểm tra tương tác')
         .addMetaTag('viewport', 'width=device-width, initial-scale=1, viewport-fit=cover')
         .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
     }
     function saveExamScore(data) {
       var sheet = SpreadsheetApp.getActiveSpreadsheet().getActiveSheet();
       if (sheet.getLastRow() === 0) {
         sheet.appendRow(["Thời gian nộp", "Họ và tên", "Lớp", "Điểm tổng", "Điểm Phần I", "Điểm Phần II", "Điểm Phần III", "Thời gian làm", "Số lần chuyển tab"]);
       }
       sheet.appendRow([new Date().toLocaleString("vi-VN"), data.studentName || "", data.studentClass || "", data.totalScore || 0, data.part1Score || 0, data.part2Score || 0, data.part3Score || 0, data.timeSpent || "", data.tabSwitches || 0]);
       return true;
     }
     ```
   * Bấm **Triển khai (Web app - Bất kỳ ai / Anyone)** $\rightarrow$ Đường link `https://script.google.com/macros/s/.../exec` vừa là **link làm bài trực tiếp trên điện thoại**, vừa tự động **lưu điểm về Google Sheets**!

