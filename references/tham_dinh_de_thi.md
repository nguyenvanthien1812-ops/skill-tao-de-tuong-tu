# Quy Trình Thẩm Định & Rà Soát Đề Thi, Lời Giải Chuẩn GDPT 2018 (Đa Môn THCS & THPT)

> File này quy định toàn bộ tiêu chí, quy trình kỹ thuật và cơ chế tương tác tự động hóa của Bộ công cụ **Thẩm định & Rà soát Đề kiểm tra** tích hợp trong skill `tao-de-toan-tuong-tu`.

---

## 🎯 Mục Tiêu & Phạm Vi Ứng Dụng

Khi giáo viên yêu cầu:
- *"thẩm định đề thi"*, *"rà soát đề thi"*, *"kiểm tra đề thi và lời giải"*
- *"xem đề đã bám sát ma trận chưa"*, *"kiểm tra xem có vượt chương trình không"*
- *"bộ công cụ kiểm tra rà soát đề"*

Bộ công cụ sẽ thực hiện:
1. **Đọc tự động 3 file đầu vào**:
   - File 1: Khung Ma trận & Bản đặc tả (`.docx`)
   - File 2: Đề kiểm tra học sinh (`.docx`)
   - File 3: Hướng dẫn chấm & Thang điểm (`.docx`)
2. **Kiểm tra 45 tiêu chí chất lượng** chia làm **8 nhóm (A–H)** nghiêm ngặt (100% có mã kiểm tra tự động qua Python kèm trạng thái `N/A` tự thích ứng theo cấu trúc đề 100% Tự luận / TN+TL / 3 phần 2025, kết hợp AI Agent thẩm định ngữ nghĩa & công thức 3 lớp).
3. **Xuất 2 tài liệu báo cáo chuyên nghiệp**:
   - `Bien_ban_tham_dinh_ToanX_MaYYY.docx`: Biên bản thẩm định Word hoàn chỉnh, có bảng biểu liền nét, chữ ký Hội đồng.
   - `Dashboard_tham_dinh_ToanX_MaYYY.xlsx`: Bảng tính Excel thống kê trực quan mức độ đạt/chưa đạt.
4. **Trình Kế hoạch sửa chữa (Correction Plan)** lên khung chat terminal / conversation:
   - Liệt kê lỗi bắt buộc sửa (Critical) và cảnh báo sư phạm (Warning).
   - Liệt kê các lỗi có thể sửa tự động (Auto-fixable).
5. **Chờ giáo viên duyệt ("OK" / "Đồng ý")**:
   - Nếu giáo viên đồng ý $\rightarrow$ chạy module `auto_fixer` để sửa trực tiếp file Word và xuất ra file có hậu tố `_FIXED.docx`, giữ nguyên 100% file gốc.

---

## 📊 Hệ Thống 45 Tiêu Chí Thẩm Định Chuẩn GDPT 2018 (8 Nhóm A–H)

### Nhóm A: Ma Trận & Bản Đặc Tả (A01 – A06)
- **A01**: Tổng điểm toàn ma trận bắt buộc $= 10,0$ điểm.
- **A02**: Có đầy đủ các dòng tổng kết bắt buộc cuối bảng (`TỔNG`, `TỈ LỆ %`, `TỈ LỆ CHUNG`).
- **A03**: Bảng Ma trận có phân bổ câu Trắc nghiệm (`N/A` nếu đề 100% Tự luận).
- **A04**: Số lượng câu hỏi trắc nghiệm trong ma trận khớp chính xác với số câu trong đề thi (`N/A` nếu đề 100% Tự luận).
- **A05**: Số lượng bài/ý hỏi tự luận trong Ma trận & Bản đặc tả khớp chính xác với đề thi (`N/A` nếu đề 100% Trắc nghiệm).
- **A06**: Mỗi mức độ nhận thức của từng bài học được tách thành dòng riêng và mã câu hỏi nằm trên cùng dòng tương ứng.

### Nhóm B: Phần Trắc Nghiệm Chuẩn GDPT 2018 (B01 – B08)
- **B01**: Câu hỏi TN nhiều lựa chọn đánh số liên tục `1..N` (`N/A` nếu đề 100% Tự luận).
- **B02**: Mỗi câu trắc nghiệm có đầy đủ 4 phương án $A, B, C, D$.
- **B03**: Phân bổ đáp án đúng cân bằng giữa $A, B, C, D$ (không thiên lệch quá 60% về 1 phương án).
- **B04**: Tổng điểm phần Trắc nghiệm nhất quán cấu trúc đề (100% TL → `N/A`; TN+TL hoặc 3 phần chuẩn 2025 → cộng đủ 10,0đ).
- **B05**: Không bị lỗi trùng lặp nội dung giữa các phương án A/B/C/D trong cùng 1 câu.
- **B06**: *(Mới)* Câu **Đúng/Sai (Phần II)** đủ 4 mệnh đề `a, b, c, d`, không có câu nào cả 4 ý đều Đúng hoặc đều Sai (`N/A` nếu không có Phần II).
- **B07**: *(Mới)* Câu **Đúng/Sai (Phần II)** có phân tầng nhận thức và HDC ghi rõ thang điểm lũy tiến chuẩn Bộ GD&ĐT (`0,1 – 0,25 – 0,5 – 1,0`) (`N/A` nếu không có Phần II).
- **B08**: *(Mới)* Câu **Trả lời ngắn (Phần III)** đáp án là số gọn (≤ 4 ký tự, tối đa 2 chữ số thập phân), ghi rõ làm tròn/đơn vị (`N/A` nếu không có Phần III).

### Nhóm C: Phần Tự Luận & Phạm Vi Kiến Thức Trên Đề (C01 – C05)
- **C01**: Tổng điểm phần tự luận khớp cấu trúc đề (`N/A` nếu đề 100% Trắc nghiệm).
- **C02**: Tổng điểm toàn đề (tất cả các phần) $= 10,0$ điểm.
- **C03**: Phần Tự luận có đầy đủ bài hỏi và ghi rõ số điểm từng bài/ý (`N/A` nếu đề 100% Trắc nghiệm).
- **C04**: Cuối đề thi có dòng kết thúc chuẩn mực `--------------------- HẾT ----------------------`. *(Có Auto-fix)*
- **C05**: Đề thi không vượt giới hạn kiến thức CT GDPT 2018 (không lẫn kiến thức CT 2006 đã bỏ/chuyển lớp).

### Nhóm D: Hướng Dẫn Chấm, Khoa Học & Ký Hiệu SI/IUPAC (D01 – D06)
- **D01**: Mã đề trong Hướng dẫn chấm khớp 100% với Mã đề trên đề thi. *(Có Auto-fix)*
- **D02**: Số đáp án trắc nghiệm trong HDC khớp với số câu TN trong đề (`N/A` nếu đề 100% Tự luận).
- **D03**: Tổng điểm barem Tự luận trong HDC khớp điểm phần TL trên đề (`N/A` nếu đề 100% Trắc nghiệm).
- **D04**: Có khung quy định "Lưu ý khi chấm bài" (làm cách khác đúng vẫn cho điểm tối đa, không làm tròn điểm thành phần). *(Có Auto-fix)*
- **D05**: *(Mới)* Nhất quán 100% đáp án giữa Bảng đáp án nhanh và phần Lời giải chi tiết; không sai điều kiện xác định hay logic nghiệm.
- **D06**: *(Mới)* Chuẩn ký hiệu khoa học, đơn vị SI (m², m/s², ĐKC 24,79 L/mol) & danh pháp IUPAC GDPT 2018.

### Nhóm E: Định Dạng, MathType OLE, Kênh Hình & In Ấn (E01 – E07)
- **E01**: Bản Đề thi 100% công thức ở định dạng MathType OLE (`Equation.DSMT4`), 0% ký hiệu `$` sót (`N/A` cho môn không có công thức toán).
- **E02**: Bản HDC 100% công thức ở định dạng MathType OLE, 0% ký hiệu `$` sót (`N/A` cho môn không có công thức toán).
- **E03**: Đồng bộ cỡ chữ công thức MathType (chuẩn 13pt–14pt toàn bài). *(Có Auto-fix)*
- **E04**: Phân số và biểu thức tầng hiển thị chuẩn, không bị co nhỏ dạng inline `\frac`. *(Có Auto-fix)*
- **E05**: Toàn bộ bảng biểu trong Ma trận, Đề và HDC kẻ khung viền liền nét 100% (`Table Grid` & `w:tcBorders`). *(Có Auto-fix)*
- **E06**: *(Mới)* Chất lượng kênh hình/đồ thị nhúng đạt chuẩn in (≥ 150 DPI, không kéo méo tỉ lệ > 15%, không tràn lề A4; `N/A` nếu không có ảnh).
- **E07**: *(Mới)* Thể thức hành chính đầy đủ (Trường/Sở, Kỳ kiểm tra, Thời gian, Họ tên/SBD), font `Times New Roman` đồng nhất & thống nhất dấu phẩy thập phân chuẩn Việt Nam. *(Có Auto-fix)*

### Nhóm F: Đối Chiếu Chéo 3 File (Cross-Check F01 – F03)
- **F01**: Từng câu hỏi trên đề khớp yêu cầu cần đạt và mức độ nhận thức trong Bản đặc tả.
- **F02**: Tổng điểm nhất quán tuyệt đối giữa Ma trận $\leftrightarrow$ Đề thi $\leftrightarrow$ Hướng dẫn chấm ($= 10,0$ điểm).
- **F03**: Số lượng câu các phần nhất quán giữa 3 file.

### Nhóm G: Tính Sư Phạm, Phân Hóa, Chống Trùng Lặp & Thời Lượng (G01 – G05)
- **G01**: Có câu/ý Vận dụng cao (VDC) phân hóa rõ nét học sinh giỏi.
- **G02**: Có bài toán/tình huống gắn ngữ cảnh thực tiễn đời sống theo tinh thần GDPT 2018.
- **G03**: Diễn đạt trong sáng, đúng chính tả kỹ thuật, cân đối cặp dấu ngoặc, không đa nghĩa.
- **G04**: *(Mới)* Không trùng lặp nội dung giữa các câu trong cùng 1 đề và chống gợi ý chéo (*Anti-clueing*).
- **G05**: *(Mới)* Khối lượng lệnh hỏi cân đối hợp lí với thời gian làm bài ghi trên đề (45 / 60 / 90 phút).

### Nhóm H: Rà Soát YCCĐ Bản Đặc Tả Theo Chương Trình GDPT 2018 (H01 – H05)
- **H01**: Bảng Bản đặc tả tách riêng 2 cột `Mức độ đánh giá` và `Yêu cầu cần đạt`, mỗi mức độ nhận thức chiếm 1 dòng độc lập.
- **H02**: Từng dòng YCCĐ khớp nội hàm và mạch kiến thức trong **Chương trình GDPT 2018 (Thông tư 32/2018/TT-BGDĐT)** đúng môn & khối lớp (kho `references/gdpt2018_yccd/` hoặc `--curriculum`). *(Có Auto-fix an toàn)*
- **H03**: Động từ đo lường trong YCCĐ khớp đúng với cấp độ nhận thức (`NB` / `TH` / `VD` / `VDC`) ghi trên cùng dòng.
- **H04**: Phạm vi Bản đặc tả phù hợp CT GDPT 2018 & tiến độ PPCT (loại trừ kiến thức CT 2006 đã bỏ/chuyển lớp).
- **H05**: Bao phủ ánh xạ mã câu hỏi (`C1`, `C2`, `Bài 1a`...) giữa Đề thi và Bản đặc tả.

---

## 🔍 Quy Chuẩn Rà Soát Từng Công Thức & Kế Hoạch Sửa Chữa Chi Tiết (Formula-Level Audit Protocol)

> [!IMPORTANT]
> Khi thẩm định đề thi, Agent và Thẩm định viên **BẮT BUỘC rà soát tỉ mỉ từng công thức toán học** (từ câu đầu đến câu cuối trong cả Đề thi và Hướng dẫn chấm), tuyệt đối không chỉ kiểm tra hình thức bên ngoài.

### 1. Quy Trình Rà Soát Công Thức 3 Lớp:
1. **Lớp 1 — Tính đúng đắn toán học & logic nghiệm**:
   - Giải soát lại từng bước biến đổi đại số, giải phương trình/hệ phương trình/bất phương trình.
   - Kiểm tra điều kiện xác định (ĐKXĐ), tập xác định, điều kiện có nghĩa của căn thức, phân thức.
   - Kiểm tra tính toán số học, quy đồng mẫu số, nhân chia dấu âm/dương, khai triển hằng đẳng thức.
   - Đảm bảo 4 phương án trắc nghiệm chỉ có duy nhất 1 đáp án đúng, các phương án nhiễu phản ánh đúng bẫy sai lầm của học sinh.
2. **Lớp 2 — Chuẩn mực ký hiệu & sư phạm GDPT 2018**:
   - Ký hiệu toán học chuẩn mực: dấu suy ra $\Rightarrow$ vs tương đương $\Leftrightarrow$, ký hiệu góc $\widehat{ABC}$, độ dài đoạn thẳng, vectơ $\vec{u}$, tập hợp $\in, \subset$.
   - Ký hiệu đơn vị chuẩn quốc tế: $\mathrm{cm, m^2, km/h}$, viết thẳng đứng không nghiêng; tên điểm hình học in hoa thẳng đứng.
3. **Lớp 3 — Chuẩn kỹ thuật & định dạng file**:
   - 100% công thức nhúng chuẩn MathType OLE (`Equation.DSMT4`), $0\%$ ký hiệu `$` thô sót lại.
   - Đồng bộ cỡ chữ 13pt–14pt toàn bài, không lệch to nhỏ.
   - Phân số hiển thị đủ chiều cao (`\dfrac`), không bị co nhỏ dạng inline fractions.

### 2. Định Dạng Kế Hoạch Sửa Chữa Chi Tiết Từng Công Thức (Bắt Buộc Trình Bày Trong Báo Cáo):
Khi phát hiện công thức có vấn đề, Agent bắt buộc xuất bảng Kế hoạch sửa chữa theo cấu trúc:
| STT | Vị trí (File & Câu) | Công thức hiện tại | Vấn đề / Lỗi sai | Công thức sửa chuẩn | Hướng xử lý |
|:---:|:---|:---|:---|:---|:---|
| 1 | Đề thi - Câu 5 | $x^2 - 4x + 4 = 0 \Leftrightarrow x = -2$ | Sai dấu nghiệm phương trình bậc 2 | $x^2 - 4x + 4 = 0 \Leftrightarrow (x - 2)^2 = 0 \Leftrightarrow x = 2$ | Thủ công |
| 2 | HDC - Bài 2b | $\frac{2x+1}{x-3}$ (inline nhỏ) | Phân số bị co nhỏ, khó đọc | $\dfrac{2x+1}{x-3}$ (Full-size) | Auto-fix |
| 3 | Đề thi - Câu 12 | `$(d): y = 2x + 1$` | Sót ký hiệu $ thô chưa qua MathType | Đối tượng MathType OLE chuẩn | Auto-fix |

---

## 💻 Hướng Dẫn Sử Dụng Bộ Công Cụ

### Cách 1: Chạy 1-Click qua file BAT (Dành cho Giáo viên)
Giáo viên nhấp đúp chuột vào file:
```text
THAM_DINH_DE_THI.bat
```
*(Nằm tại thư mục gốc của phần mềm)*.
Cửa sổ tương tác mở ra, Thầy/Cô chỉ cần kéo thả 3 file `.docx` vào và nhấn Enter.

### Cách 2: Chạy qua Dòng lệnh CLI (Dành cho Lập trình viên / Agent)
```bash
python .agents/skills/tao-de-toan-tuong-tu/scripts/tham_dinh/exam_reviewer_cli.py \
  --matrix     "đường_dẫn_ma_tran.docx" \
  --exam       "đường_dẫn_de_thi.docx" \
  --rubric     "đường_dẫn_huong_dan_cham.docx" \
  --output     "thư_mục_lưu_kết_quả" \
  --subject    math \
  --grade      8 \
  --curriculum "đường_dẫn_ct_gdpt2018.pdf" \
  --ppct       "đường_dẫn_ppct.docx" \
  --school     "THCS Chu Văn An" \
  --teacher    "Nguyễn Thị Mai"
```
*(Tham số `--subject` hỗ trợ: `math`, `khtn`, `physics`, `chemistry`, `biology`, `literature`, `english`; `--curriculum` và `--ppct` là tuỳ chọn bổ sung khi muốn đối chiếu theo file riêng của Sở/Trường.)*

### Cách 3: Agent Tự Động Thực Thi Trong Hội Thoại
Khi người dùng cung cấp đường dẫn hoặc file trong chat:
1. Agent gọi script `exam_reviewer_cli.py` với cờ `--no-fix` để chạy thẩm định và sinh báo cáo.
2. Trình bảng tóm tắt kết quả và Kế hoạch sửa chữa (Correction Plan) cho người dùng xem.
3. Hỏi người dùng: *"Thầy/Cô có đồng ý để em tự động sửa các mục có thể Auto-fix (như bổ sung dấu HẾT, sửa mã đề HDC, thêm lưu ý chấm...) không ạ?"*
4. Khi người dùng xác nhận **"OK" / "Đồng ý"** $\rightarrow$ Agent gọi module `auto_fixer` để sửa và cung cấp đường dẫn file `_FIXED.docx` hoàn thiện.
