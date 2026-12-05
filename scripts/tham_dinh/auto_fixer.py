# -*- coding: utf-8 -*-
"""
auto_fixer.py
─────────────
Tự động sửa các lỗi fixable trong file Word đề thi và HDC
dựa trên kế hoạch sửa đã được Giáo viên phê duyệt.

Luồng:
  1. Nhận list FindingItem (fixable=True) đã được GV duyệt
  2. Áp dụng fix lên file Word (exam_path, rubric_path)
  3. Lưu file mới ra output_dir
  4. Trả về dict kết quả
"""
from __future__ import annotations
import os
import re
import shutil
from typing import Optional

from tham_dinh.exam_extractor import ExamData
from tham_dinh.exam_validator import FindingItem


def _require_license():
    """Kiem tra ban quyen truoc khi su dung chuc nang tham dinh."""
    try:
        import os as _os, sys as _sys
        # tham_dinh/ nam trong scripts/, nen di len 1 cap de tim license_manager.py
        _cur = _os.path.dirname(_os.path.abspath(__file__))
        _scripts_dir = _os.path.dirname(_cur)
        for _d in [_cur, _scripts_dir]:
            if _d not in _sys.path:
                _sys.path.insert(0, _d)
        import license_manager
        return license_manager.require_valid_license()
    except ImportError:
        raise PermissionError(
            "LOI BAN QUYEN: Khong tim thay license_manager.py. "
            "Vui long kich hoat ban quyen truoc khi su dung chuc nang tham dinh de thi."
        )


_require_license()


# ──────────────────────────────────────────────────────────────────────────────
# INDIVIDUAL FIXERS
# ──────────────────────────────────────────────────────────────────────────────

def _fix_add_end_marker(exam_path: str, exam_out: str) -> str:
    """Thêm dòng HẾT cuối đề thi nếu chưa có."""
    try:
        import docx
        doc = docx.Document(exam_path)
        full_text = " ".join(p.text for p in doc.paragraphs).lower()
        if 'hết' not in full_text:
            from docx.shared import Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12)
            r = p.add_run("--------------------- HẾT ----------------------\n"
                          "(Cán bộ coi thi không giải thích gì thêm)")
            r.italic = True
            r.font.name = 'Times New Roman'
            r.font.size = Pt(12)
            doc.save(exam_out)
            return f"✅ Đã thêm dòng HẾT vào cuối Đề thi → {os.path.basename(exam_out)}"
        else:
            shutil.copy2(exam_path, exam_out)
            return "ℹ️ Đề thi đã có dòng HẾT, không cần sửa."
    except Exception as e:
        return f"❌ Lỗi khi thêm dòng HẾT: {e}"


def _fix_add_rubric_note(rubric_path: str, rubric_out: str) -> str:
    """Thêm mục Lưu ý khi chấm bài vào cuối HDC nếu chưa có."""
    try:
        import docx
        from docx.shared import Pt, RGBColor
        doc = docx.Document(rubric_path)
        full_text = " ".join(p.text for p in doc.paragraphs).lower()
        if 'lưu ý khi chấm' not in full_text and 'lưu ý:' not in full_text:
            p_h = doc.add_paragraph()
            p_h.paragraph_format.space_before = Pt(10)
            r_h = p_h.add_run("Lưu ý khi chấm bài:")
            r_h.bold = True
            r_h.font.name = 'Times New Roman'
            r_h.font.size = Pt(13)

            notes = [
                "1. Thí sinh làm theo cách khác đúng vẫn cho điểm tối đa theo từng phần tương ứng.",
                "2. Điểm toàn bài là tổng điểm các câu không làm tròn, thang điểm 10,0 điểm.",
                "3. Ở bài hình học, nếu học sinh không vẽ hình hoặc vẽ sai hình cơ bản thì không chấm điểm phần đó."
            ]
            for note in notes:
                pn = doc.add_paragraph()
                pn.paragraph_format.left_indent = docx.shared.Cm(0.4)
                pn.paragraph_format.space_before = Pt(1)
                pn.paragraph_format.space_after  = Pt(2)
                rn = pn.add_run(note)
                rn.font.name = 'Times New Roman'
                rn.font.size = Pt(12)

            doc.save(rubric_out)
            return f"✅ Đã thêm mục 'Lưu ý khi chấm bài' vào cuối HDC → {os.path.basename(rubric_out)}"
        else:
            shutil.copy2(rubric_path, rubric_out)
            return "ℹ️ HDC đã có mục Lưu ý, không cần sửa."
    except Exception as e:
        return f"❌ Lỗi khi thêm Lưu ý: {e}"


def _fix_rubric_exam_code(rubric_path: str, rubric_out: str, correct_code: str) -> str:
    """Sửa Mã đề trong HDC thành đúng mã đề của Đề thi."""
    try:
        import docx
        doc = docx.Document(rubric_path)

        # Tìm và sửa trong các đoạn văn
        changed = 0
        code_pattern = re.compile(r'[Mm]ã\s*đề\s*[:\s]*\d+')
        for para in doc.paragraphs:
            if code_pattern.search(para.text):
                for run in para.runs:
                    if re.search(r'\d+', run.text) and 'đề' in para.text.lower():
                        new_text = code_pattern.sub(f'Mã đề: {correct_code}', run.text)
                        if new_text != run.text:
                            run.text = new_text
                            changed += 1

        # Tìm trong bảng
        for tbl in doc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        if code_pattern.search(para.text):
                            for run in para.runs:
                                new_text = code_pattern.sub(f'Mã đề: {correct_code}', run.text)
                                if new_text != run.text:
                                    run.text = new_text
                                    changed += 1

        doc.save(rubric_out)
        return (f"✅ Đã sửa Mã đề trong HDC thành '{correct_code}' "
                f"({changed} vị trí) → {os.path.basename(rubric_out)}")
    except Exception as e:
        return f"❌ Lỗi khi sửa Mã đề HDC: {e}"


# ──────────────────────────────────────────────────────────────────────────────
# MAIN AUTO-FIX RUNNER
# ──────────────────────────────────────────────────────────────────────────────

def _fix_standardize_mathtype(docx_path: str, out_path: str) -> str:
    """
    Chuẩn hóa cỡ chữ MathType OLE về 13pt đồng đều cho toàn bộ file.
    Gọi hàm standardize_doc_to_mathtype() đã có sẵn trong pipeline.
    Cũng giúp cải thiện hiển thị phân số (pipeline sẽ rerender MTEF).
    """
    try:
        import sys
        import importlib

        # Đảm bảo thư mục scripts nằm trong sys.path
        scripts_dir = os.path.normpath(
            os.path.join(os.path.dirname(__file__), '..', '..')
        )
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)

        # Thử import module chuẩn hóa MathType
        try:
            mod = importlib.import_module('standardize_word_mathtype')
            standardize_fn = getattr(mod, 'standardize_doc_to_mathtype', None)
        except ImportError:
            standardize_fn = None

        if standardize_fn is None:
            # Fallback: copy file và ghi hướng dẫn thủ công
            shutil.copy2(docx_path, out_path)
            return (
                "⚠️ Không tìm thấy module standardize_word_mathtype. "
                "Vui lòng mở file bằng MathType → Format → Define Sizes → "
                "đặt Full (cỡ chữ chính) = 13pt → Apply to All."
            )

        result = standardize_fn(docx_path, out_path)
        if result and os.path.exists(out_path):
            return f"✅ Đã chuẩn hóa cỡ chữ MathType về 13pt → {os.path.basename(out_path)}"
        else:
            shutil.copy2(docx_path, out_path)
            return "⚠️ Hàm chuẩn hóa chạy nhưng không tạo file output — đã giữ nguyên file gốc."

    except Exception as e:
        try:
            shutil.copy2(docx_path, out_path)
        except Exception:
            pass
        return f"❌ Lỗi khi chuẩn hóa MathType: {e}"


def _fix_table_borders(docx_path: str, out_path: str) -> str:
    """Kẻ lại viền bảng liền nét 100% (w:tblBorders + w:tcBorders cho mọi ô kể cả vMerge)."""
    try:
        import docx
        from docx.oxml import parse_xml
        from docx.oxml.ns import qn

        doc = docx.Document(docx_path)
        fixed_tables = 0
        for tbl in doc.tables:
            if len(tbl.rows) < 2:
                continue
            first_txt = " ".join(c.text.strip().lower() for c in tbl.rows[0].cells)
            if len(tbl.rows) <= 2 and any(k in first_txt for k in ('cộng hòa', 'độc lập', 'a.', 'b.')):
                continue
            tblPr = tbl._tbl.tblPr
            for old_b in tblPr.findall(qn('w:tblBorders')):
                tblPr.remove(old_b)
            tblPr.append(parse_xml(
                '<w:tblBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                '</w:tblBorders>'
            ))
            for tr in tbl._tbl.tr_lst:
                for tc in tr.tc_lst:
                    tcPr = tc.get_or_add_tcPr()
                    for old_cb in tcPr.findall(qn('w:tcBorders')):
                        tcPr.remove(old_cb)
                    tcPr.append(parse_xml(
                        '<w:tcBorders xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                        '<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                        '<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                        '<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                        '</w:tcBorders>'
                    ))
            fixed_tables += 1
        doc.save(out_path)
        return f"✅ Đã kẻ viền liền nét 100% cho {fixed_tables} bảng → {os.path.basename(out_path)}"
    except Exception as e:
        return f"❌ Lỗi khi kẻ viền bảng: {e}"


def _fix_decimal_commas(docx_path: str, out_path: str) -> str:
    """Chuẩn hóa dấu chấm thập phân (3.5 → 3,5) trên text run chuẩn Việt Nam, bảo toàn 100% OLE."""
    try:
        import docx
        doc = docx.Document(docx_path)
        pat = re.compile(r'(?<![\w.])(\d+)\.(\d+)(?![\w.])')
        replaced = 0

        def _fix_para(p):
            nonlocal replaced
            for run in p.runs:
                if run.text and '.' in run.text:
                    new_txt, n = pat.subn(r'\1,\2', run.text)
                    if n > 0:
                        run.text = new_txt
                        replaced += n

        for p in doc.paragraphs:
            _fix_para(p)
        for tbl in doc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        _fix_para(p)
        doc.save(out_path)
        return f"✅ Đã chuẩn hóa {replaced} số thập phân sang dấu phẩy → {os.path.basename(out_path)}"
    except Exception as e:
        return f"❌ Lỗi khi chuẩn hóa dấu thập phân: {e}"


def _fix_standardize_yccd(matrix_path: str, matrix_out: str, data: ExamData) -> str:
    """
    Chuẩn hóa câu chữ Yêu cầu cần đạt (YCCĐ) trong bảng Bản đặc tả
    theo nguyên văn gần nhất từ Chương trình GDPT 2018.
    """
    try:
        import docx
        from docx.shared import Pt

        if not matrix_path or not os.path.exists(matrix_path):
            return "⚠️ Không tìm thấy file Ma trận/Bản đặc tả đầu vào để chuẩn hóa YCCĐ."

        audit = getattr(data, "spec_audit", {}) or {}
        spec_rows = audit.get("rows", [])
        targets = [
            sr for sr in spec_rows
            if getattr(sr, "safe_autofix", False) and sr.matched_yccd
        ]
        if not targets:
            shutil.copy2(matrix_path, matrix_out)
            return "ℹ️ Các dòng YCCĐ Bản đặc tả đã đạt chuẩn hoặc chưa có bản đối chiếu thay thế."

        doc = docx.Document(matrix_path)
        replaced = 0
        for tbl in doc.tables:
            if len(tbl.rows) < 4:
                continue
            hdr_blob = " ".join(
                c.text.strip().lower() for r in tbl.rows[:3] for c in r.cells
            )
            if "yêu cầu cần đạt" not in hdr_blob and "yccđ" not in hdr_blob:
                continue

            col_yccd = None
            for c in range(len(tbl.columns)):
                col_txt = " ".join(
                    tbl.rows[r].cells[c].text.strip().lower()
                    for r in range(min(3, len(tbl.rows)))
                )
                if "yêu cầu cần đạt" in col_txt or "yccđ" in col_txt:
                    col_yccd = c
                    break
            if col_yccd is None:
                continue

            for row in tbl.rows[1:]:
                cell = row.cells[col_yccd]
                cur_txt = cell.text.strip()
                for sr in targets:
                    if sr.spec_yccd and sr.spec_yccd.strip() == cur_txt:
                        cell.text = ""
                        p = cell.paragraphs[0]
                        run = p.add_run(f"- {sr.matched_yccd}")
                        run.font.name = "Times New Roman"
                        run.font.size = Pt(11)
                        replaced += 1
                        break
            break

        doc.save(matrix_out)
        if replaced > 0:
            return f"✅ Đã chuẩn hóa {replaced} dòng YCCĐ theo CT GDPT 2018 → {os.path.basename(matrix_out)}"
        return "ℹ️ Không có dòng YCCĐ nào cần ghi đè thêm."
    except Exception as e:
        return f"❌ Lỗi khi chuẩn hóa YCCĐ: {e}"


def run_auto_fix(
    approved_items: list,       # [FindingItem] đã được GV phê duyệt
    data: ExamData,
    exam_path: str,
    rubric_path: str,
    output_dir: str,
    matrix_path: str = "",
) -> dict:
    """
    Thực thi auto-fix cho các FindingItem được phê duyệt.
    Lưu file đã sửa vào output_dir với hậu tố _FIXED.
    """
    os.makedirs(output_dir, exist_ok=True)
    results = []

    exam_base   = os.path.splitext(os.path.basename(exam_path))[0]
    rubric_base = os.path.splitext(os.path.basename(rubric_path))[0]
    exam_out    = os.path.join(output_dir, exam_base   + "_FIXED.docx")
    rubric_out  = os.path.join(output_dir, rubric_base + "_FIXED.docx")
    matrix_out  = ""
    if matrix_path and os.path.exists(matrix_path):
        matrix_base = os.path.splitext(os.path.basename(matrix_path))[0]
        matrix_out  = os.path.join(output_dir, matrix_base + "_FIXED.docx")
        shutil.copy2(matrix_path, matrix_out)

    # Copy file gốc làm nền để sửa
    shutil.copy2(exam_path,   exam_out)
    shutil.copy2(rubric_path, rubric_out)

    # Theo dõi các fix cần chạy trên cùng file (tránh chạy trùng lặp)
    _mathtype_exam_fixed   = False
    _mathtype_rubric_fixed = False

    for item in approved_items:
        code = item.code
        print(f"[AutoFix] Áp dụng fix {code}: {item.fix_action}")

        if code == "C04":   # Thêm dòng HẾT
            res = _fix_add_end_marker(exam_out, exam_out)
            results.append(f"**[{code}]** {res}")

        elif code == "D01":   # Sửa/bổ sung Mã đề trong HDC
            res = _fix_rubric_exam_code(rubric_out, rubric_out, data.exam_code or "")
            results.append(f"**[{code}]** {res}")

        elif code == "D04":   # Thêm Lưu ý chấm bài
            res = _fix_add_rubric_note(rubric_out, rubric_out)
            results.append(f"**[{code}]** {res}")

        elif code == "H02":   # Chuẩn hóa YCCĐ Bản đặc tả theo CT GDPT 2018
            if matrix_out:
                res = _fix_standardize_yccd(matrix_out, matrix_out, data)
            else:
                res = "⚠️ Chưa truyền đường dẫn file Ma trận/Bản đặc tả (matrix_path) để xuất bản sửa."
            results.append(f"**[{code}]** {res}")

        elif code == "E05":   # Kẻ lại viền bảng liền nét 100%
            b_iss = getattr(data, "border_issues", {}) or {}
            if b_iss.get("matrix", 0) > 0 and matrix_out:
                results.append(f"**[E05 – Ma trận]** {_fix_table_borders(matrix_out, matrix_out)}")
            if b_iss.get("exam", 0) > 0:
                results.append(f"**[E05 – Đề thi]** {_fix_table_borders(exam_out, exam_out)}")
            if b_iss.get("rubric", 0) > 0:
                results.append(f"**[E05 – HDC]** {_fix_table_borders(rubric_out, rubric_out)}")

        elif code == "E07":   # Chuẩn hóa dấu phẩy thập phân chuẩn Việt Nam
            results.append(f"**[E07 – Đề thi]** {_fix_decimal_commas(exam_out, exam_out)}")

        elif code in ("E03", "E04"):   # Chuẩn hóa cỡ chữ & phân số MathType
            # Chỉ chạy một lần cho mỗi file dù cả E03 lẫn E04 cùng được duyệt
            if not _mathtype_exam_fixed:
                res_e = _fix_standardize_mathtype(exam_out, exam_out)
                results.append(f"**[E03/E04 – Đề thi]** {res_e}")
                _mathtype_exam_fixed = True
            if not _mathtype_rubric_fixed:
                res_r = _fix_standardize_mathtype(rubric_out, rubric_out)
                results.append(f"**[E03/E04 – HDC]** {res_r}")
                _mathtype_rubric_fixed = True

        else:
            results.append(f"**[{code}]** ℹ️ Lỗi này cần sửa thủ công — em đã ghi rõ hướng dẫn trong báo cáo.")

    return {
        "exam_fixed":   exam_out,
        "rubric_fixed": rubric_out,
        "matrix_fixed": matrix_out,
        "results":      results,
        "summary":      f"Đã xử lý {len(approved_items)} hạng mục auto-fix. "
                        f"File đã sửa lưu tại: {output_dir}"
    }


def parse_approved_items(
    user_input: str,
    fixable_items: list
) -> list:
    """
    Phân tích câu trả lời của GV để xác định item nào được phê duyệt.
    GV có thể: OK / Đồng ý (tất cả), Bỏ qua 2,3 (bỏ qua số 2 và 3), Fix 1,4 (chỉ fix 1 và 4)
    """
    inp = user_input.strip().lower()

    # Đồng ý tất cả
    if any(kw in inp for kw in ['ok', 'đồng ý', 'sửa hết', 'sửa tất cả', 'yes', 'được']):
        skip_nums = set()
        # Kiểm tra có "bỏ qua" không
        m_skip = re.search(r'bỏ\s*qua\s*([\d,\s]+)', inp)
        if m_skip:
            skip_nums = set(int(n.strip()) for n in re.findall(r'\d+', m_skip.group(1)))
        return [item for i, item in enumerate(fixable_items, 1) if i not in skip_nums]

    # Chỉ fix một số item
    m_fix = re.search(r'fix\s*([\d,\s]+)', inp)
    if m_fix:
        fix_nums = set(int(n.strip()) for n in re.findall(r'\d+', m_fix.group(1)))
        return [item for i, item in enumerate(fixable_items, 1) if i in fix_nums]

    # Không nhận ra lệnh
    return []