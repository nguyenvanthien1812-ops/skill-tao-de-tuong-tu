# -*- coding: utf-8 -*-
"""
exam_extractor.py
─────────────────
Module trích xuất dữ liệu từ 3 file: Ma trận/Bản đặc tả, Đề thi, Hướng dẫn chấm.
Trả về ExamData chuẩn hoá để các validator dùng chung.

Lưu ý cấu trúc thực tế đề Toán THCS/THPT:
  - Phương án A/B/C/D thường nằm trong TABLE 1 hàng × 4 cột (hoặc 2×2)
    với OLE objects (công thức MathType) → python-docx không đọc được text
  - Bảng ma trận có merged cells → dùng XML để đọc đúng số ô thực
  - Ô TN trong ma trận có dạng "4(1đ)" → số câu = 4, điểm = 1đ
  - Dòng Tổng trong ma trận có dạng "29(10đ)" → số câu = 29, điểm thật = 10đ
"""
from __future__ import annotations
import re
import os
from dataclasses import dataclass, field
from typing import Optional

import docx
from docx import Document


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
# DATA MODELS
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class MatrixEntry:
    """Một dòng trong Ma trận / Bản đặc tả."""
    tt: str = ""
    chu_de: str = ""
    noi_dung: str = ""
    muc_do: str = ""          # Nhận biết / Thông hiểu / Vận dụng / Vận dụng cao
    tn_nb: int = 0
    tl_nb: float = 0.0
    tn_th: int = 0
    tl_th: float = 0.0
    tn_vd: int = 0
    tl_vd: float = 0.0
    tn_vdc: int = 0
    tl_vdc: float = 0.0
    tong_cau: int = 0
    tong_diem: float = 0.0
    ma_cau: str = ""          # "C1, C2, C17a..."


@dataclass
class SpecEntry:
    """Một dòng trong Bản đặc tả đề kiểm tra."""
    tt: str = ""
    chu_de: str = ""
    noi_dung: str = ""
    muc_do: str = ""          # Nhận biết / Thông hiểu / Vận dụng / Vận dụng cao
    yccd_text: str = ""       # Yêu cầu cần đạt
    ma_cau: str = ""          # "C1, C2, C17a..."


@dataclass
class TNQuestion:
    """Một câu trắc nghiệm trong đề thi."""
    num: int = 0
    stem: str = ""
    choices: list = field(default_factory=list)   # [A, B, C, D]
    answer: str = ""          # Đáp án đúng (từ HDC)
    solution: str = ""
    topic: str = ""           # Chủ đề/bài học
    level: str = ""           # NB / TH / VD / VDC
    has_image: bool = False


@dataclass
class TFQuestion:
    """Một câu trắc nghiệm Đúng/Sai (Phần II — 4 mệnh đề a, b, c, d)."""
    num: int = 0
    stem: str = ""
    statements: list = field(default_factory=list)  # [(label, text), ...]
    answers: dict = field(default_factory=dict)     # {'a': 'Đ'/'S', ...}


@dataclass
class SAQuestion:
    """Một câu trả lời ngắn (Phần III)."""
    num: int = 0
    stem: str = ""
    answer: str = ""


@dataclass
class EssayQuestion:
    """Một bài tự luận."""
    num: int = 0
    title: str = ""
    points_total: float = 0.0
    intro: str = ""
    sub_items: list = field(default_factory=list)  # list of EssaySubItem
    has_image: bool = False


@dataclass
class EssaySubItem:
    label: str = ""           # "a)", "b)", ...
    stem: str = ""
    points: float = 0.0
    level: str = ""           # NB / TH / VD / VDC
    solution_steps: list = field(default_factory=list)  # [(step_text, points), ...]


@dataclass
class ExamData:
    """Container tất cả dữ liệu trích xuất từ 3 file."""
    # Ma trận
    matrix_entries: list = field(default_factory=list)   # [MatrixEntry]
    matrix_total_tn: int = 0
    matrix_total_tl_items: int = 0
    matrix_total_score: float = 0.0
    matrix_tn_score: float = 0.0
    matrix_tl_score: float = 0.0
    matrix_ratio: dict = field(default_factory=dict)     # {NB:%, TH:%, VD:%, VDC:%}
    matrix_has_summary_rows: bool = False
    matrix_table_count: int = 0

    # Bản đặc tả & Rà soát YCCĐ GDPT 2018
    spec_entries: list = field(default_factory=list)     # [SpecEntry]
    spec_has_separate_cols: bool = False
    spec_single_level_per_row: bool = True
    spec_has_summary_rows: bool = False
    spec_audit: dict = field(default_factory=dict)

    # Đề thi
    exam_code: str = ""
    exam_title: str = ""
    exam_duration: str = ""
    tn_questions: list = field(default_factory=list)     # [TNQuestion]
    tf_questions: list = field(default_factory=list)     # [TFQuestion]
    sa_questions: list = field(default_factory=list)     # [SAQuestion]
    essay_questions: list = field(default_factory=list)  # [EssayQuestion]
    exam_tn_score: float = 0.0
    exam_tf_score: float = 0.0
    exam_sa_score: float = 0.0
    exam_tl_score: float = 0.0
    exam_has_end_marker: bool = False
    exam_image_refs: list = field(default_factory=list)

    # Hướng dẫn chấm
    rubric_code: str = ""
    rubric_answers: dict = field(default_factory=dict)          # {câu_num: "A"/"B"/"C"/"D"}
    rubric_detail_answers: dict = field(default_factory=dict)   # Đáp án trích từ lời giải chi tiết
    rubric_tf_answers: dict = field(default_factory=dict)       # {câu_num: {'a':'Đ', ...}}
    rubric_sa_answers: dict = field(default_factory=dict)       # {câu_num: "12,5"}
    rubric_has_tf_scoring_rule: bool = False
    rubric_solutions: list = field(default_factory=list)
    rubric_has_note: bool = False
    rubric_total_score: float = 0.0

    # Kiểm định kỹ thuật nâng cao (E05, E06, E07)
    border_issues: dict = field(default_factory=dict)           # {'matrix': int, 'exam': int, 'rubric': int}
    image_metrics: list = field(default_factory=list)           # [{file, dpi_x, dpi_y, distortion_pct, overflows_a4}]
    exam_fonts: list = field(default_factory=list)
    exam_header_checks: dict = field(default_factory=dict)

    # OLE/Format
    exam_ole_count: int = 0
    exam_residual_dollar: int = 0
    rubric_ole_count: int = 0
    rubric_residual_dollar: int = 0

    # E03/E04 — Cỡ chữ & phân số OLE (danh sách chiều cao EMU của từng OLE object)
    exam_ole_heights: list = field(default_factory=list)   # [int, ...] chiều cao EMU mỗi OLE
    exam_small_fractions: int = 0    # Số OLE nghi là phân số bị co nhỏ
    rubric_ole_heights: list = field(default_factory=list)
    rubric_small_fractions: int = 0

    # Raw text (để fallback)
    matrix_raw: str = ""
    exam_raw: str = ""
    rubric_raw: str = ""


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _safe_float(s: str) -> float:
    """Chuyển chuỗi số kiểu '2,25' hoặc '(1đ)' thành float."""
    if not s:
        return 0.0
    s = str(s).replace(',', '.').replace('đ', '').replace('(', '').replace(')', '').strip()
    m = re.search(r'[\d]+\.?[\d]*', s)
    return float(m.group()) if m else 0.0


def _safe_int(s: str) -> int:
    """Lấy số nguyên đầu tiên trong chuỗi."""
    m = re.search(r'\d+', str(s))
    return int(m.group()) if m else 0


def _extract_text(doc: Document) -> str:
    """Trích xuất toàn bộ text từ Document (kể cả bảng)."""
    parts = []
    for p in doc.paragraphs:
        parts.append(p.text)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                parts.append(cell.text)
    return "\n".join(parts)


def _tc_text(tc_elem) -> str:
    """Lấy text từ một <w:tc> element (tránh OLE làm mất text)."""
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    texts = [t.text for t in tc_elem.iter(f'{ns}t') if t.text]
    return ''.join(texts).strip()


def _tc_has_ole(tc_elem) -> bool:
    """Kiểm tra cell có chứa OLE object không."""
    from lxml import etree
    xml_str = etree.tostring(tc_elem, encoding='unicode')
    return 'w:object' in xml_str or 'OLEObject' in xml_str


def _row_real_cells(row) -> list:
    """
    Đọc danh sách (text, has_ole) cho từng ô thực của row (bỏ merged duplicates).
    Word API row.cells() trả về ô bị lặp khi merge → phải dùng XML.
    """
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    tc_list = row._tr.findall(f'.//{ns}tc')
    result = []
    for tc in tc_list:
        result.append((_tc_text(tc), _tc_has_ole(tc)))
    return result


def _count_ole_objects(docx_path: str) -> dict:
    """Đếm số OLE object và $ sót trong file DOCX."""
    try:
        import zipfile
        ole_count = 0
        residual = 0
        with zipfile.ZipFile(docx_path, 'r') as z:
            ole_count = sum(1 for n in z.namelist()
                            if 'oleObject' in n and n.endswith('.bin'))
            if 'word/document.xml' in z.namelist():
                xml = z.read('word/document.xml').decode('utf-8', errors='ignore')
                wt_texts = re.findall(r'<w:t[^>]*>(.*?)</w:t>', xml)
                for txt in wt_texts:
                    residual += txt.count('$')
        return {'ole_count': ole_count, 'residual_count': residual,
                'ok': ole_count > 0 and residual == 0}
    except Exception as e:
        return {'ole_count': 0, 'residual_count': -1, 'ok': False, 'error': str(e)}


def _analyze_ole_sizes(docx_path: str) -> dict:
    r"""
    Phân tích cỡ chữ và phân số co nhỏ trong các OLE MathType.

    Phương pháp:
    - Đọc kích thước của từng <w:object> trong document.xml:
      + Kiểu 1: <wp:extent cx="..." cy="..."/>
      + Kiểu 2: <v:shape ... style="...width:...;height:..."/> (Word MathType truyền thống)
      + Kiểu 3: <w:object w:dxaOrig="..." w:dyaOrig="...">
    - Đơn vị quy đổi: pt hoặc EMU (1 pt = 12700 EMU = 20 dxa).
    - Cỡ chữ chuẩn 13pt–14pt → chiều cao chữ ≈ 10–18 pt.
    - Phân số inline co nhỏ (E04): chiều cao 12–20 pt nhưng bề rộng >= 25 pt
      (công thức phân số dạng \frac bị ép dòng inline thay vì \dfrac display).
    - Cỡ chữ lệch chuẩn (E03): các công thức chữ thường lệch > 40% so với median.

    Trả về:
        {
            'heights': [int, ...],      # danh sách cy EMU của từng OLE
            'widths':  [int, ...],      # danh sách cx EMU
            'small_fractions': int,     # số OLE nghi phân số co nhỏ
            'outlier_count': int,       # số OLE cỡ chữ lệch chuẩn
            'ok': bool
        }
    """
    try:
        import zipfile
        import statistics

        heights = []
        widths  = []

        with zipfile.ZipFile(docx_path, 'r') as z:
            if 'word/document.xml' not in z.namelist():
                return {'heights': [], 'widths': [], 'small_fractions': 0,
                        'outlier_count': 0, 'ok': False}
            xml = z.read('word/document.xml').decode('utf-8', errors='ignore')

        # Tách từng khối <w:object ... </w:object>
        obj_blocks = re.findall(
            r'<w:object\b[^>]*>.*?</w:object>',
            xml, flags=re.DOTALL
        )

        for blk in obj_blocks:
            # 1. wp:extent (EMU trực tiếp)
            m_wp = re.search(r'<wp:extent\s+cx="(\d+)"\s+cy="(\d+)"', blk)
            if m_wp:
                cx, cy = int(m_wp.group(1)), int(m_wp.group(2))
                if cx > 50_000 and cy > 50_000:
                    heights.append(cy)
                    widths.append(cx)
                    continue

            # 2. v:shape style="width:Xpt;height:Ypt" (MathType OLE phổ biến)
            m_v = re.search(r'<v:shape[^>]+style=["\']([^"\']+)["\']', blk)
            if m_v:
                style = m_v.group(1)
                mw = re.search(r'width:([0-9.]+)pt', style)
                mh = re.search(r'height:([0-9.]+)pt', style)
                if mw and mh:
                    cx = int(float(mw.group(1)) * 12700)
                    cy = int(float(mh.group(1)) * 12700)
                    if cx > 50_000 and cy > 50_000:
                        heights.append(cy)
                        widths.append(cx)
                        continue

            # 3. w:dxaOrig / w:dyaOrig (1 dxa = 635 EMU)
            m_dxa = re.search(r'w:dxaOrig="(\d+)"\s+w:dyaOrig="(\d+)"', blk)
            if m_dxa:
                cx = int(m_dxa.group(1)) * 635
                cy = int(m_dxa.group(2)) * 635
                if cx > 50_000 and cy > 50_000:
                    heights.append(cy)
                    widths.append(cx)
                    continue

        # Fallback toàn văn nếu không match qua w:object
        if not heights:
            for s in re.findall(r'<v:shape[^>]+style=["\']([^"\']+)["\']', xml):
                mw = re.search(r'width:([0-9.]+)pt', s)
                mh = re.search(r'height:([0-9.]+)pt', s)
                if mw and mh:
                    cx = int(float(mw.group(1)) * 12700)
                    cy = int(float(mh.group(1)) * 12700)
                    if cx > 50_000 and cy > 50_000:
                        heights.append(cy)
                        widths.append(cx)

        if not heights:
            return {'heights': [], 'widths': [], 'small_fractions': 0,
                    'outlier_count': 0, 'ok': True}

        # Đổi ra đơn vị pt để tính toán trực quan
        heights_pt = [h / 12700 for h in heights]
        widths_pt  = [w / 12700 for w in widths]

        # ── Phát hiện phân số co nhỏ (E04) ──────────────────────────────────
        # Phân số inline: chiều cao nằm trong mức văn bản (12–20pt) nhưng chiều rộng lớn (>= 25pt)
        small_fractions = sum(
            1 for h, w in zip(heights_pt, widths_pt)
            if 12.0 <= h <= 20.0 and w >= 25.0
        )

        # ── Phát hiện cỡ chữ không đồng bộ (E03) ────────────────────────────
        # Lấy median của các công thức dòng thông thường (h < 22pt)
        regular = [h for h in heights_pt if h < 22.0]
        outlier_count = 0
        if len(regular) >= 5:
            med = statistics.median(regular)
            if med > 0:
                # Lệch > 40% so với median kích thước chuẩn
                outlier_count = sum(
                    1 for h in regular
                    if abs(h - med) / med > 0.40
                )

        return {
            'heights': heights,
            'widths':  widths,
            'small_fractions': small_fractions,
            'outlier_count': outlier_count,
            'ok': True
        }

    except Exception as e:
        return {'heights': [], 'widths': [], 'small_fractions': 0,
                'outlier_count': 0, 'ok': False, 'error': str(e)}


# ──────────────────────────────────────────────────────────────────────────────
# MATRIX EXTRACTOR
# ──────────────────────────────────────────────────────────────────────────────

def _parse_matrix_cell(val: str):
    """
    Parse ô ma trận dạng '4(1đ)' hoặc '4(1,0đ)' → (so_cau=4, diem=1.0).
    Nếu chỉ có số như '4' → (4, 0.0).
    Nếu rỗng → (0, 0.0).
    """
    if not val:
        return 0, 0.0
    # Dạng "N(Xđ)" hoặc "N(X,Yđ)"
    m = re.match(r'(\d+)\s*\(([^)]+)\)', val)
    if m:
        return int(m.group(1)), _safe_float(m.group(2))
    # Chỉ là số
    v = _safe_float(val)
    return _safe_int(val), v


def _extract_matrix(doc: Document, data: ExamData):
    """
    Trích xuất Ma trận & Bản đặc tả từ document.

    Cấu trúc bảng ma trận chuẩn GDPT 2018 (12 cột thực):
      Col 0: TT
      Col 1: Chương/Chủ đề
      Col 2: Nội dung/Đơn vị kiến thức
      Col 3: TN_NB  (dạng "4(1đ)")
      Col 4: TL_NB  (dạng "1(0,5đ)")
      Col 5: TN_TH
      Col 6: TL_TH
      Col 7: TN_VD
      Col 8: TL_VD
      Col 9: TN_VDC
      Col 10: TL_VDC
      Col 11: Tổng điểm (dạng "7(2,25đ)22,5%")
    """
    data.matrix_table_count = len(doc.tables)
    data.matrix_raw = _extract_text(doc)

    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'

    # Từ khoá header — bỏ qua các dòng này
    HEADER_KW = [
        'mức độ đánh giá', 'tnkq', 'nhận biết', 'thông hiểu',
        'vận dụng', 'nội dung/đơn vị', 'chương/ chủ đề',
        'tt (1)', 'tt(1)', 'chương/chủ đề'
    ]

    total_score_found = 0.0
    has_tong_row = False
    has_ti_le_row = False

    for tbl in doc.tables:
        if len(tbl.rows) < 4:
            continue

        entries = []

        for r_idx, row in enumerate(tbl.rows):
            cells_raw = _row_real_cells(row)      # [(text, has_ole), ...]
            cells     = [c[0] for c in cells_raw] # chỉ text
            row_text  = ' '.join(cells).lower()

            # Bỏ qua dòng header (chỉ xét 3 hàng đầu của bảng)
            if r_idx < 3 and any(kw in row_text for kw in HEADER_KW):
                continue

            # Dòng Tổng: "Tổng" ở cột 0
            if cells and 'tổng' in cells[0].lower():
                has_tong_row = True
                # Ô cuối: "29(10đ)" → lấy số trong ngoặc = điểm thật
                last = cells[-1]
                m_br = re.search(r'\((\d+[\.,]?\d*)\s*đ?\)', last)
                if m_br:
                    total_score_found = _safe_float(m_br.group(1))
                else:
                    # Thử tìm số ≤ 15 ở cuối
                    nums = re.findall(r'\d+[\.,]?\d*', last)
                    for n in reversed(nums):
                        v = _safe_float(n)
                        if 0 < v <= 15:
                            total_score_found = v
                            break
                continue

            # Dòng Tỉ lệ
            if cells and ('tỉ lệ' in cells[0].lower() or 'tỉ lệ' in row_text[:20]):
                has_ti_le_row = True
                continue

            # Bỏ dòng quá ít ô hoặc rỗng
            non_empty = [c for c in cells if c.strip()]
            if len(non_empty) < 3 or len(cells) < 8:
                continue

            # Dòng dữ liệu
            entry = MatrixEntry()
            entry.tt       = cells[0]
            entry.chu_de   = cells[1] if len(cells) > 1 else ''
            entry.noi_dung = cells[2] if len(cells) > 2 else ''

            if len(cells) >= 12:
                entry.tn_nb,  entry.tl_nb  = _parse_matrix_cell(cells[3])
                _,            tl_nb_d       = _parse_matrix_cell(cells[4])
                if entry.tl_nb == 0:
                    entry.tl_nb = tl_nb_d
                entry.tn_th,  _             = _parse_matrix_cell(cells[5])
                _,            tl_th_d       = _parse_matrix_cell(cells[6])
                entry.tl_th                 = tl_th_d
                entry.tn_vd,  _             = _parse_matrix_cell(cells[7])
                _,            tl_vd_d       = _parse_matrix_cell(cells[8])
                entry.tl_vd                 = tl_vd_d
                entry.tn_vdc, _             = _parse_matrix_cell(cells[9])
                _,            tl_vdc_d      = _parse_matrix_cell(cells[10])
                entry.tl_vdc                = tl_vdc_d
                # Ô tổng điểm — ưu tiên số trong ngoặc
                cau_tong, diem_tong         = _parse_matrix_cell(cells[11])
                entry.tong_cau              = cau_tong
                entry.tong_diem             = diem_tong if diem_tong > 0 else _safe_float(cells[11])
            elif len(cells) >= 8:
                entry.tn_nb, _ = _parse_matrix_cell(cells[3])
                entry.tn_th, _ = _parse_matrix_cell(cells[5])
                _, diem_tong   = _parse_matrix_cell(cells[-1])
                entry.tong_diem = diem_tong if diem_tong > 0 else _safe_float(cells[-1])

            total_q = entry.tn_nb + entry.tn_th + entry.tn_vd + entry.tn_vdc
            if entry.noi_dung or entry.chu_de or total_q > 0:
                entries.append(entry)

        if entries:
            data.matrix_entries = entries
            data.matrix_total_tn = sum(
                e.tn_nb + e.tn_th + e.tn_vd + e.tn_vdc for e in entries
            )
            # Ưu tiên dòng Tổng (đáng tin nhất)
            if total_score_found > 0:
                data.matrix_total_score = total_score_found
            else:
                data.matrix_total_score = round(
                    sum(e.tong_diem for e in entries if 0 < e.tong_diem <= 15), 2
                )
            data.matrix_has_summary_rows = has_tong_row and has_ti_le_row
            break

    _extract_spec_table(doc, data)


def _extract_spec_table(doc: Document, data: ExamData):
    """
    Trích xuất Bảng 2 (Bản đặc tả đề kiểm tra) từ document.
    Hỗ trợ cả mẫu tách riêng cột Mức độ đánh giá & Yêu cầu cần đạt (11–21 cột)
    lẫn mẫu gộp cột kiểu cũ để H01 phát hiện chính xác.
    """
    HEADER_CHECK_KW = (
        'yêu cầu cần đạt', 'yccđ', 'mức độ đánh giá',
        'câu hỏi trong đề', 'mã câu trong đề', 'mã câu hỏi'
    )
    LEVEL_MARKERS = ('nhận biết', 'thông hiểu', 'vận dụng cao', 'vận dụng')

    for tbl in doc.tables:
        if len(tbl.rows) < 4 or len(tbl.columns) < 5:
            continue

        ncols = len(tbl.columns)
        # Xác định số hàng header thực tế trước (1, 2 hoặc 3 hàng)
        start_row = 1
        for r_idx in range(min(3, len(tbl.rows))):
            r_cells = [re.sub(r'\s+', ' ', c.text).strip().lower() for c in tbl.rows[r_idx].cells]
            r_blob = " ".join(r_cells)
            # Nếu ô đầu đã là số thứ tự (1, 2...) hoặc mức độ (nhận biết...) thì đây là hàng dữ liệu
            if r_idx >= 1 and (r_cells[0].isdigit() or any(m in r_cells for m in ('nhận biết', 'thông hiểu', 'vận dụng', 'vận dụng cao'))):
                break
            if any(kw in r_blob for kw in HEADER_CHECK_KW) or any(
                x in r_cells for x in ('b', 'h', 'vd', 'vdc', 'tn (b)', 'nb', 'th')
            ) or 'phần i' in r_blob or 'số câu hỏi' in r_blob or 'số câu' in r_blob:
                start_row = r_idx + 1

        # Gom text chỉ trong các hàng header cho từng cột để xác định cấu trúc
        col_headers = []
        for c in range(ncols):
            parts = []
            for r in range(min(start_row, len(tbl.rows))):
                try:
                    t = re.sub(r'\s+', ' ', tbl.rows[r].cells[c].text).strip()
                    if t and t not in parts:
                        parts.append(t)
                except Exception:
                    pass
            col_headers.append(" ".join(parts).lower())

        all_hdr_blob = " | ".join(col_headers)
        if 'yêu cầu cần đạt' not in all_hdr_blob and 'yccđ' not in all_hdr_blob:
            # Không phải Bản đặc tả có YCCĐ
            continue

        col_tt = None
        col_chu_de = None
        col_noi_dung = None
        col_muc_do = None
        col_yccd = None
        col_qids = None

        for c, h in enumerate(col_headers):
            is_count_col = any(x in h for x in ('số câu', 'lệnh hỏi', 'phần i', 'tn (', 'tl ('))
            if col_tt is None and c == 0 and ('tt' in h or 'stt' in h):
                col_tt = c
            elif col_chu_de is None and not is_count_col and ('chủ đề' in h or 'chương' in h or 'mạch' in h):
                col_chu_de = c
            elif col_noi_dung is None and not is_count_col and ('nội dung' in h or 'đơn vị kiến thức' in h):
                col_noi_dung = c
            elif col_muc_do is None and not is_count_col and (
                'mức độ đánh giá' in h or 'mức độ nhận thức' in h or h == 'mức độ'
            ):
                col_muc_do = c
            elif col_yccd is None and not is_count_col and ('yêu cầu cần đạt' in h or 'yccđ' in h):
                col_yccd = c
            elif c >= 4 and ('câu hỏi trong đề' in h or 'mã câu' in h or (h == 'câu hỏi')):
                col_qids = c

        if col_tt is None:
            col_tt = 0
        if col_chu_de is None:
            col_chu_de = 1
        if col_noi_dung is None:
            col_noi_dung = 2

        if col_yccd is None:
            continue

        separate_cols = (col_muc_do is not None and col_muc_do != col_yccd)
        if col_muc_do is None:
            col_muc_do = col_yccd

        spec_entries = []
        has_tong = False
        has_tile = False
        single_level_per_row = True
        last_tt, last_cd, last_nd = "", "", ""

        for r_idx in range(start_row, len(tbl.rows)):
            cells = [c.text.strip() for c in tbl.rows[r_idx].cells]
            if not any(cells):
                continue

            c0 = re.sub(r'\s+', ' ', cells[0]).strip().lower() if cells else ""
            c1 = re.sub(r'\s+', ' ', cells[1]).strip().lower() if len(cells) > 1 else ""
            is_tong_row = (
                (c0.startswith('tổng') and not c0.startswith('tổng hợp'))
                or (not c0 and c1.startswith(('tổng số', 'tổng điểm', 'tổng cộng', 'tổng (ý)')))
            )
            is_tile_row = (
                c0.startswith(('tỉ lệ', 'tỷ lệ'))
                or (not c0 and c1.startswith(('tỉ lệ', 'tỷ lệ')))
            )
            if is_tong_row:
                has_tong = True
                continue
            if is_tile_row:
                has_tile = True
                continue

            tt_val = cells[col_tt] if col_tt < len(cells) else ""
            cd_val = cells[col_chu_de] if col_chu_de < len(cells) else ""
            nd_val = cells[col_noi_dung] if col_noi_dung < len(cells) else ""
            md_val = cells[col_muc_do] if col_muc_do < len(cells) else ""
            yc_val = cells[col_yccd] if col_yccd < len(cells) else ""
            qid_val = cells[col_qids] if (col_qids is not None and col_qids < len(cells)) else ""

            if tt_val:
                last_tt = tt_val
            else:
                tt_val = last_tt
            if cd_val:
                last_cd = cd_val
            else:
                cd_val = last_cd
            if nd_val:
                last_nd = nd_val
            else:
                nd_val = last_nd

            # Phát hiện gộp nhiều mức độ vào 1 dòng
            check_blob = (md_val + "\n" + yc_val).lower()
            found_levels = [m for m in LEVEL_MARKERS if m in check_blob]
            # Lưu ý: 'vận dụng' là substring của 'vận dụng cao', loại trừ trùng đếm
            if 'vận dụng cao' in found_levels and 'vận dụng' in found_levels:
                # Chỉ giữ 'vận dụng' nếu xuất hiện độc lập ngoài cụm 'vận dụng cao'
                stripped = check_blob.replace('vận dụng cao', '')
                if 'vận dụng' not in stripped:
                    found_levels.remove('vận dụng')
            if len(found_levels) >= 2 and not separate_cols:
                single_level_per_row = False
            elif separate_cols and len([m for m in LEVEL_MARKERS if m in md_val.lower()]) >= 2:
                stripped_md = md_val.lower().replace('vận dụng cao', '')
                cnt_md = sum(1 for m in ('nhận biết', 'thông hiểu', 'vận dụng cao') if m in md_val.lower())
                if 'vận dụng' in stripped_md:
                    cnt_md += 1
                if cnt_md >= 2:
                    single_level_per_row = False

            if yc_val or md_val:
                spec_entries.append(
                    SpecEntry(
                        tt=tt_val,
                        chu_de=cd_val,
                        noi_dung=nd_val,
                        muc_do=md_val,
                        yccd_text=yc_val,
                        ma_cau=qid_val,
                    )
                )

        if spec_entries:
            data.spec_entries = spec_entries
            data.spec_has_separate_cols = separate_cols
            data.spec_single_level_per_row = single_level_per_row
            data.spec_has_summary_rows = has_tong and has_tile
            break


# ──────────────────────────────────────────────────────────────────────────────
# EXAM EXTRACTOR (Đề thi học sinh)
# ──────────────────────────────────────────────────────────────────────────────

def _elem_text(elem) -> str:
    """Lấy text từ XML element (paragraph hoặc table cell)."""
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    texts = [t.text for t in elem.iter(f'{ns}t') if t.text]
    return ''.join(texts).strip()


def _elem_has_ole(elem) -> bool:
    """Kiểm tra element có chứa OLE object."""
    from lxml import etree
    xml_str = etree.tostring(elem, encoding='unicode')
    return 'w:object' in xml_str or 'OLEObject' in xml_str


def _extract_exam(doc: Document, data: ExamData):
    """
    Trích xuất đề thi: mã đề, câu TN, bài TL.

    Lưu ý: phương án A/B/C/D trong đề Toán MathType nằm trong TABLE
    (1 hàng × 4 cột, hoặc 2 hàng × 2 cột). Mỗi ô có OLE object (công thức).
    Cần duyệt body XML để xử lý đúng thứ tự paragraph & table.
    """
    raw = _extract_text(doc)
    data.exam_raw = raw

    # Mã đề
    m_code = re.search(r'[Mm]ã\s*đề[:\s]*(\d+)', raw)
    if m_code:
        data.exam_code = m_code.group(1)

    # Thời gian
    m_time = re.search(r'(\d+)\s*phút', raw)
    if m_time:
        data.exam_duration = m_time.group(1) + ' phút'

    # Đánh dấu HẾT
    data.exam_has_end_marker = bool(
        re.search(r'[-─]+\s*hết\s*[-─]+', raw, re.IGNORECASE)
        or 'hết' in raw.lower()
    )

    ns   = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    body = doc.element.body

    tn_pattern    = re.compile(r'^Câu\s+(\d+)[.\s:(]', re.IGNORECASE)
    essay_pattern = re.compile(r'^Bài\s+(\d+)[.\s:(]', re.IGNORECASE)

    tn_questions    = []
    tf_questions    = []
    sa_questions    = []
    essay_questions = []
    current_section = "mc"   # "mc" | "tf" | "sa" | "essay"
    current_tn      = None
    current_tf      = None
    current_sa      = None
    current_essay   = None

    def flush_all():
        nonlocal current_tn, current_tf, current_sa, current_essay
        if current_tn:
            tn_questions.append(current_tn)
            current_tn = None
        if current_tf:
            tf_questions.append(current_tf)
            current_tf = None
        if current_sa:
            sa_questions.append(current_sa)
            current_sa = None
        if current_essay:
            essay_questions.append(current_essay)
            current_essay = None

    for elem in body:
        tag = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag

        # ── PARAGRAPH ──
        if tag == 'p':
            p_text   = _elem_text(elem)
            has_ole  = _elem_has_ole(elem)

            if not p_text and not has_ole:
                continue

            p_low = p_text.lower()
            # Nhận diện chuyển Phần (Phần I / Phần II Đúng-Sai / Phần III Trả lời ngắn / Tự luận)
            if re.search(r'^\s*(phần\s+[ivx1-4]+\b|i{1,3}\.\s*trắc nghiệm|i{1,3}\.\s*tự luận)', p_low):
                flush_all()
                if any(k in p_low for k in ('đúng/sai', 'đúng sai', 'đúng - sai', 'đúng – sai')):
                    current_section = "tf"
                elif any(k in p_low for k in ('trả lời ngắn', 'điền đáp án', 'điền khuyết')):
                    current_section = "sa"
                elif 'tự luận' in p_low:
                    current_section = "essay"
                elif any(k in p_low for k in ('nhiều phương án', 'nhiều lựa chọn', 'trắc nghiệm')):
                    current_section = "mc"
                continue

            # Bài tự luận (luôn nhận diện bất kể đang ở section nào)
            m_es = essay_pattern.match(p_text)
            if m_es:
                flush_all()
                pts_m = re.search(r'\([\s]*([\d,\.]+)\s*điểm\)', p_text)
                pts   = _safe_float(pts_m.group(1)) if pts_m else 0.0
                current_essay = EssayQuestion(
                    num=int(m_es.group(1)), title=p_text, points_total=pts
                )
                continue

            # Câu hỏi (phân luồng theo section: mc / tf / sa / essay)
            m_tn = tn_pattern.match(p_text)
            if m_tn:
                q_num = int(m_tn.group(1))
                flush_all()
                if current_section == "tf":
                    current_tf = TFQuestion(num=q_num, stem=p_text)
                elif current_section == "sa":
                    current_sa = SAQuestion(num=q_num, stem=p_text)
                elif current_section == "essay" or re.search(r'\(\s*[\d,\.]+\s*điểm\s*\)', p_text):
                    pts_m = re.search(r'\([\s]*([\d,\.]+)\s*điểm\)', p_text)
                    pts   = _safe_float(pts_m.group(1)) if pts_m else 0.0
                    current_essay = EssayQuestion(num=q_num, title=p_text, points_total=pts)
                else:
                    current_tn = TNQuestion(num=q_num, stem=p_text)
                continue

            # Mệnh đề a), b), c), d) của câu Đúng/Sai
            if current_tf and re.match(r'^[a-d][.)]\s*', p_text, re.IGNORECASE):
                lbl = p_text[0].lower()
                current_tf.statements.append((lbl, p_text))
                continue

            # Phương án A/B/C/D trong paragraph thường (không OLE)
            if current_tn and re.match(r'^[A-D][.\s]', p_text):
                current_tn.choices.append(p_text)
                continue

            # Phương án A/B/C/D trong paragraph chỉ có "A." + OLE
            if current_tn and has_ole and re.match(r'^[A-D]\.?\s*$', p_text):
                label = p_text.rstrip('. ') or chr(65 + len(current_tn.choices))
                current_tn.choices.append(f"{label}.[OLE]")
                continue

            # Sub-item tự luận: a), b), ...
            if current_essay and re.match(r'^[a-e][.)]', p_text):
                pts_m = re.search(r'\([\s]*([\d,\.]+)\s*điểm\)', p_text)
                pts   = _safe_float(pts_m.group(1)) if pts_m else 0.0
                sub   = EssaySubItem(label=p_text[:2], stem=p_text, points=pts)
                current_essay.sub_items.append(sub)
                continue

            # Nối thêm văn bản thân câu cho TF / SA nếu bị tách đoạn
            if current_tf and not current_tf.statements:
                current_tf.stem = (current_tf.stem + " " + p_text).strip()
            elif current_sa:
                current_sa.stem = (current_sa.stem + " " + p_text).strip()

        # ── TABLE (phương án A/B/C/D nằm trong table) ──
        elif tag == 'tbl':
            tr_list = elem.findall(f'.//{ns}tr')

            # TABLE phương án: nhỏ (1–2 hàng, 2–4 cột), chứa A/B/C/D
            if current_tn and len(tr_list) <= 2:
                choices_found = []
                for tr in tr_list:
                    tc_list = tr.findall(f'.//{ns}tc')
                    for tc in tc_list:
                        cell_text = _tc_text(tc)
                        cell_ole  = _tc_has_ole(tc)
                        if re.match(r'^[A-D][.\s]?', cell_text) or cell_ole:
                            if cell_ole and not re.match(r'^[A-D]', cell_text):
                                label = chr(65 + len(choices_found))
                                choices_found.append(f"{label}.[OLE]")
                            else:
                                choices_found.append(cell_text if cell_text else f"{chr(65+len(choices_found))}.[OLE]")
                if choices_found:
                    current_tn.choices.extend(choices_found)
            elif current_tf and len(tr_list) <= 5:
                # Bảng mệnh đề Đúng/Sai
                for tr in tr_list:
                    for tc in tr.findall(f'.//{ns}tc'):
                        ct = _tc_text(tc)
                        if re.match(r'^[a-d][.)]\s*', ct, re.IGNORECASE):
                            current_tf.statements.append((ct[0].lower(), ct))

    flush_all()

    data.tn_questions    = tn_questions
    data.tf_questions    = tf_questions
    data.sa_questions    = sa_questions
    data.essay_questions = essay_questions
    data.exam_tn_score   = round(len(tn_questions) * 0.25, 2)
    data.exam_tf_score   = round(len(tf_questions) * 1.0, 2)
    data.exam_sa_score   = round(len(sa_questions) * 0.5, 2)
    data.exam_tl_score   = round(sum(e.points_total for e in essay_questions), 2)


# ──────────────────────────────────────────────────────────────────────────────
# RUBRIC EXTRACTOR (Hướng dẫn chấm)
# ──────────────────────────────────────────────────────────────────────────────

def _extract_rubric(doc: Document, data: ExamData):
    """Trích xuất Hướng dẫn chấm: đáp án TN + barem TL."""
    raw = _extract_text(doc)
    data.rubric_raw = raw

    # Mã đề trong HDC
    m_code = re.search(r'[Mm]ã\s*đề[:\s]*(\d+)', raw)
    if m_code:
        data.rubric_code = m_code.group(1)

    data.rubric_has_note = any(kw in raw.lower() for kw in [
        'lưu ý khi chấm', 'lưu ý:', 'lưu ý chung', 'học sinh làm cách khác', 'thí sinh làm theo cách giải khác'
    ])

    # Trích đáp án từ bảng — bảng đáp án có header dạng "Câu 1", "Câu 2", ...
    answers = {}
    for tbl in doc.tables:
        if len(tbl.rows) < 2:
            continue
        # Dùng XML để đọc header đúng
        header_cells = _row_real_cells(tbl.rows[0])
        header_texts = [c[0] for c in header_cells]
        if any('câu' in h.lower() for h in header_texts):
            # Dòng thứ 2 là đáp án
            ans_cells = _row_real_cells(tbl.rows[1])
            ans_texts  = [c[0] for c in ans_cells]
            for h, a in zip(header_texts, ans_texts):
                m = re.search(r'\d+', h)
                if m and a.strip() in ('A', 'B', 'C', 'D'):
                    answers[int(m.group())] = a.strip()

    data.rubric_answers = answers

    # Trích đáp án chi tiết trong lời giải (VD: "Câu 1: ... Chọn A" hoặc "Đáp án: B") cho D05
    detail_answers = {}
    cur_q = None
    for line in raw.splitlines():
        m_q = re.match(r'^\s*Câu\s+(\d+)\b', line, re.IGNORECASE)
        if m_q:
            cur_q = int(m_q.group(1))
        if cur_q is not None:
            m_ans = re.search(r'(?:chọn|đáp\s*án(?:\s*đúng)?)\s*[:.]?\s*\b([A-D])\b', line, re.IGNORECASE)
            if m_ans and cur_q not in detail_answers:
                detail_answers[cur_q] = m_ans.group(1).upper()
    data.rubric_detail_answers = detail_answers

    # Trích đáp án Đúng/Sai (Phần II) & Trả lời ngắn (Phần III) từ HDC
    raw_low = raw.lower()
    data.rubric_has_tf_scoring_rule = any(
        kw in raw_low for kw in ('0,1', '0.1', 'lũy tiến', 'đúng 1 ý', '1 ý đúng')
    ) and any(kw in raw_low for kw in ('0,25', '0.25', '0,5', '0.5'))

    tf_ans = {}
    sa_ans = {}
    in_tf_sec = False
    in_sa_sec = False
    cur_tf_q = None
    for line in raw.splitlines():
        ll = line.strip().lower()
        if re.search(r'phần\s+[ivx23]+', ll):
            in_tf_sec = any(k in ll for k in ('đúng/sai', 'đúng sai', 'đúng - sai', 'đúng – sai'))
            in_sa_sec = any(k in ll for k in ('trả lời ngắn', 'điền đáp'))
            cur_tf_q = None
            continue
        if in_tf_sec:
            mq = re.search(r'câu\s+(\d+)', ll)
            if mq:
                cur_tf_q = int(mq.group(1))
                tf_ans.setdefault(cur_tf_q, {})
            if cur_tf_q is not None:
                for lbl, val in re.findall(r'\b([a-d])\s*[.):\-–]\s*(đúng|sai|đ|s)\b', ll):
                    tf_ans[cur_tf_q][lbl] = 'Đ' if val.startswith('đ') else 'S'
        elif in_sa_sec:
            m_sa = re.search(r'câu\s+(\d+)\s*[:.\-–]\s*([\-–]?\d+(?:[,\.]\d+)?)', ll)
            if m_sa:
                sa_ans[int(m_sa.group(1))] = m_sa.group(2).strip()
    data.rubric_tf_answers = tf_ans
    data.rubric_sa_answers = sa_ans

    # Tổng điểm barem TL
    tl_score = 0.0
    for tbl in doc.tables:
        if len(tbl.rows) < 2 or len(tbl.columns) < 2:
            continue
        last_header = tbl.rows[0].cells[-1].text.strip().lower()
        if 'điểm' in last_header:
            for row in tbl.rows[1:]:
                tl_score += _safe_float(row.cells[-1].text)
    data.rubric_total_score = round(tl_score, 2)


# ──────────────────────────────────────────────────────────────────────────────
# TECHNICAL QUALITY EXTRACTORS (E05 VIỀN BẢNG, E06 KÊNH HÌNH DPI, E07 IN ẤN)
# ──────────────────────────────────────────────────────────────────────────────

def _analyze_table_borders(doc: Document) -> int:
    """
    Đếm số ô bảng có nội dung (không phải bảng phương án/khung tiêu đề không kẻ viền)
    nhưng bị thiếu đường viền cả ở cấp toàn bảng lẫn cấp ô.
    """
    from docx.oxml.ns import qn
    missing_cells = 0
    for tbl in doc.tables:
        if len(tbl.rows) < 2:
            continue
        # Bỏ qua bảng tiêu đề 1 hàng hoặc bảng phương án 1-2 hàng A/B/C/D không kẻ khung
        first_txt = " ".join(c.text.strip().lower() for c in tbl.rows[0].cells)
        if len(tbl.rows) <= 2 and any(k in first_txt for k in ('cộng hòa', 'độc lập', 'a.', 'b.')):
            continue
        tblPr = tbl._tbl.tblPr
        has_tbl_border = False
        if tblPr is not None:
            tb = tblPr.find(qn('w:tblBorders'))
            if tb is not None and any(
                el.get(qn('w:val')) not in (None, 'none', 'nil') for el in tb
            ):
                has_tbl_border = True
        style_name = (tbl.style.name or "").lower() if tbl.style else ""
        if 'grid' in style_name:
            has_tbl_border = True
        if has_tbl_border:
            continue
        for tr in tbl._tbl.tr_lst:
            for tc in tr.tc_lst:
                tcPr = tc.tcPr
                has_tc_b = False
                if tcPr is not None:
                    tcb = tcPr.find(qn('w:tcBorders'))
                    if tcb is not None and any(
                        el.get(qn('w:val')) not in (None, 'none', 'nil') for el in tcb
                    ):
                        has_tc_b = True
                if not has_tc_b:
                    missing_cells += 1
    return missing_cells


def _analyze_images_dpi(docx_path: str) -> list:
    """
    Phân tích độ phân giải thực tế (DPI), tỉ lệ biến dạng và khả năng tràn lề A4
    của các hình ảnh kỹ thuật (PNG/JPG) nhúng trong file DOCX (bỏ qua ảnh OLE WMF nhỏ).
    """
    metrics = []
    try:
        import zipfile
        from io import BytesIO
        from xml.etree import ElementTree as ET
        try:
            from PIL import Image
            has_pil = True
        except ImportError:
            has_pil = False

        with zipfile.ZipFile(docx_path, 'r') as z:
            rels_xml = z.read('word/_rels/document.xml.rels').decode('utf-8', errors='ignore') if 'word/_rels/document.xml.rels' in z.namelist() else ""
            doc_xml = z.read('word/document.xml').decode('utf-8', errors='ignore') if 'word/document.xml' in z.namelist() else ""
            if not rels_xml or not doc_xml:
                return []

            rid_to_target = {}
            for m in re.finditer(r'Id="(rId\d+)"[^>]+Target="([^"]+)"', rels_xml):
                rid_to_target[m.group(1)] = m.group(2)

            # Tìm các khối <w:drawing> ... </w:drawing>
            for blk in re.findall(r'<w:drawing\b[^>]*>.*?</w:drawing>', doc_xml, flags=re.DOTALL):
                m_ext = re.search(r'<wp:extent\s+cx="(\d+)"\s+cy="(\d+)"', blk)
                m_rid = re.search(r'r:embed="(rId\d+)"', blk)
                if not (m_ext and m_rid):
                    continue
                target = rid_to_target.get(m_rid.group(1), "")
                if not target.lower().endswith(('.png', '.jpg', '.jpeg')):
                    continue
                media_path = f"word/{target.lstrip('/')}" if not target.startswith('word/') else target
                if media_path not in z.namelist():
                    continue
                cx, cy = int(m_ext.group(1)), int(m_ext.group(2))
                disp_w_in = cx / 914400.0
                disp_h_in = cy / 914400.0
                # Bỏ qua icon/công thức quá nhỏ (< 0.8 inch cả 2 chiều)
                if disp_w_in < 0.8 and disp_h_in < 0.8:
                    continue
                dpi_x = dpi_y = 300.0
                distort = 0.0
                w_px = h_px = 0
                if has_pil:
                    try:
                        img = Image.open(BytesIO(z.read(media_path)))
                        w_px, h_px = img.size
                        dpi_x = round(w_px / max(disp_w_in, 0.01), 1)
                        dpi_y = round(h_px / max(disp_h_in, 0.01), 1)
                        nat_ratio = w_px / max(h_px, 1)
                        disp_ratio = disp_w_in / max(disp_h_in, 0.01)
                        distort = round(abs(nat_ratio - disp_ratio) / max(nat_ratio, 0.01) * 100, 1)
                    except Exception:
                        pass
                # Bề rộng vùng in A4 chuẩn (21cm - 3.5cm lề ≈ 6.9 inch)
                overflows = disp_w_in > 7.1
                metrics.append({
                    'file': os.path.basename(media_path),
                    'w_px': w_px, 'h_px': h_px,
                    'disp_w_in': round(disp_w_in, 2), 'disp_h_in': round(disp_h_in, 2),
                    'dpi_x': dpi_x, 'dpi_y': dpi_y,
                    'distortion_pct': distort,
                    'overflows_a4': overflows,
                })
    except Exception:
        return []
    return metrics


def _analyze_fonts_and_header(doc: Document, raw_text: str) -> tuple[list, dict]:
    """Phân tích font chữ chính và các yếu tố thể thức hành chính trên Đề thi."""
    fonts = set()
    for p in doc.paragraphs[:120]:
        for run in p.runs:
            if run.text.strip() and run.font.name:
                fonts.add(run.font.name)
    # Khung tiêu đề thường nằm ở bảng đầu trang (doc.tables[0]) hoặc vài đoạn đầu
    header_parts = [p.text for p in doc.paragraphs[:15] if p.text.strip()]
    if doc.tables:
        for row in doc.tables[0].rows:
            for cell in row.cells:
                if cell.text.strip():
                    header_parts.append(cell.text.strip())
    head_zone = ("\n".join(header_parts) + "\n" + raw_text[:900]).lower()
    checks = {
        'has_org': any(k in head_zone for k in ('trường', 'sở gd', 'phòng gd', 'ubnd')),
        'has_exam_name': any(k in head_zone for k in ('kiểm tra', 'đề thi', 'khảo sát', 'học kì', 'học kỳ')),
        'has_time': bool(re.search(r'\d+\s*phút', head_zone)),
        'has_student_info': any(k in head_zone for k in ('họ và tên', 'họ tên', 'sbd', 'số báo danh', 'lớp')),
    }
    return sorted(fonts), checks


# ──────────────────────────────────────────────────────────────────────────────
# MAIN ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

def extract_exam_data(
    matrix_path: str,
    exam_path: str,
    rubric_path: str
) -> ExamData:
    """
    Trích xuất toàn bộ dữ liệu từ 3 file.
    Trả về ExamData chuẩn hoá để các validator sử dụng.
    """
    data = ExamData()

    print(f"[Extractor] Đọc Ma trận: {os.path.basename(matrix_path)}")
    doc_matrix = Document(matrix_path)
    _extract_matrix(doc_matrix, data)

    print(f"[Extractor] Đọc Đề thi: {os.path.basename(exam_path)}")
    doc_exam = Document(exam_path)
    _extract_exam(doc_exam, data)

    print(f"[Extractor] Đọc Hướng dẫn chấm: {os.path.basename(rubric_path)}")
    doc_rubric = Document(rubric_path)
    _extract_rubric(doc_rubric, data)

    print(f"[Extractor] Kiểm định OLE: {os.path.basename(exam_path)}")
    ole_exam   = _count_ole_objects(exam_path)
    ole_rubric = _count_ole_objects(rubric_path)
    data.exam_ole_count         = ole_exam['ole_count']
    data.exam_residual_dollar   = ole_exam['residual_count']
    data.rubric_ole_count       = ole_rubric['ole_count']
    data.rubric_residual_dollar = ole_rubric['residual_count']

    print(f"[Extractor] Phân tích cỡ chữ & phân số OLE: {os.path.basename(exam_path)}")
    size_exam   = _analyze_ole_sizes(exam_path)
    size_rubric = _analyze_ole_sizes(rubric_path)
    data.exam_ole_heights       = size_exam.get('heights', [])
    data.exam_small_fractions   = size_exam.get('small_fractions', 0)
    data.rubric_ole_heights     = size_rubric.get('heights', [])
    data.rubric_small_fractions = size_rubric.get('small_fractions', 0)
    data.__dict__['_exam_ole_outliers']   = size_exam.get('outlier_count', 0)
    data.__dict__['_rubric_ole_outliers'] = size_rubric.get('outlier_count', 0)

    # Phân tích E05 (viền bảng), E06 (kênh hình DPI), E07 (font & thể thức hành chính)
    data.border_issues = {
        'matrix': _analyze_table_borders(doc_matrix),
        'exam':   _analyze_table_borders(doc_exam),
        'rubric': _analyze_table_borders(doc_rubric),
    }
    data.image_metrics = _analyze_images_dpi(exam_path)
    data.exam_fonts, data.exam_header_checks = _analyze_fonts_and_header(doc_exam, data.exam_raw)

    print(f"[Extractor] ✓ Hoàn tất. TN={len(data.tn_questions)}, Đ/S={len(data.tf_questions)}, "
          f"TLN={len(data.sa_questions)}, TL={len(data.essay_questions)} bài, "
          f"Ma trận={len(data.matrix_entries)} dòng, Đặc tả={len(data.spec_entries)} dòng.")
    return data


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 4:
        d = extract_exam_data(sys.argv[1], sys.argv[2], sys.argv[3])
        print(f"Matrix score: {d.matrix_total_score}")
        print(f"Matrix TN: {d.matrix_total_tn}")
        print(f"Exam TN: {len(d.tn_questions)} câu / {d.exam_tn_score}đ")
        print(f"Rubric answers: {d.rubric_answers}")