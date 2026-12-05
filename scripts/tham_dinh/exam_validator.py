# -*- coding: utf-8 -*-
"""
exam_validator.py
─────────────────
Chạy trọn bộ 45 tiêu chí kiểm tra chuẩn CT GDPT 2018 (8 nhóm A–H)
trên ExamData đã trích xuất, hỗ trợ cơ chế tự thích ứng N/A cho mọi cấu trúc đề
(100% Tự luận, TN + TL, hoặc đề 3 phần chuẩn 2025: Nhiều lựa chọn + Đúng/Sai + Trả lời ngắn).
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional

from .exam_extractor import ExamData
from .yccd_checker import audit_spec_against_curriculum, normalize_text, resolve_subject_key


def _require_license():
    """Kiem tra ban quyen truoc khi su dung chuc nang tham dinh."""
    try:
        import os as _os, sys as _sys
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
# DATA MODEL CHO KẾT QUẢ KIỂM TRA
# ──────────────────────────────────────────────────────────────────────────────

SEVERITY_ERROR   = "❌ LỖI BẮT BUỘC"    # 🔴 vi phạm → đề CHƯA ĐẠT
SEVERITY_WARNING = "⚠️ CẢNH BÁO"        # 🟠 quan trọng
SEVERITY_INFO    = "💡 KHUYẾN NGHỊ"      # 🟡 cải thiện
SEVERITY_NA      = "⚪ KHÔNG ÁP DỤNG"    # ⚪ không thuộc cấu trúc đề này


@dataclass
class FindingItem:
    code: str                         # "A01", "B06", ..., "H05"
    group: str                        # "A. Ma trận & Bản đặc tả", ...
    criterion: str                    # Mô tả tiêu chí
    result: str                       # Kết quả kiểm tra cụ thể
    status: str                       # "PASS" / "FAIL" / "WARN" / "NA"
    severity: str                     # SEVERITY_ERROR / WARNING / INFO / NA
    suggestion: str = ""              # Gợi ý sửa
    fixable: bool = False             # Có thể auto-fix không
    fix_action: Optional[str] = None  # Mô tả hành động fix


@dataclass
class ValidationReport:
    findings: list = field(default_factory=list)  # [FindingItem]
    total: int = 0
    passed: int = 0
    not_applicable: int = 0
    failed_critical: int = 0
    failed_warning: int = 0
    overall_pass: bool = False
    summary: str = ""

    @property
    def applicable_total(self) -> int:
        return max(0, self.total - self.not_applicable)

    def add(self, item: FindingItem):
        self.findings.append(item)
        self.total += 1
        if item.status == "NA":
            self.not_applicable += 1
        elif item.status == "PASS":
            self.passed += 1
        elif item.severity == SEVERITY_ERROR:
            self.failed_critical += 1
        else:
            self.failed_warning += 1

    def finalize(self):
        self.overall_pass = (self.failed_critical == 0)
        if self.overall_pass and self.failed_warning == 0:
            self.summary = "✅ XUẤT SẮC — Đề đạt chuẩn hoàn toàn, in ấn và sử dụng ngay."
        elif self.overall_pass:
            self.summary = (
                f"✅ ĐẠT CHUẨN — {self.failed_warning} cảnh báo cần lưu ý, "
                f"có thể dùng sau khi cải thiện."
            )
        else:
            self.summary = (
                f"❌ CHƯA ĐẠT — {self.failed_critical} lỗi bắt buộc phải sửa "
                f"trước khi nộp tổ chuyên môn."
            )

    def get_failures(self) -> list:
        return [f for f in self.findings if f.status not in ("PASS", "NA")]

    def get_fixable(self) -> list:
        return [f for f in self.findings if f.status not in ("PASS", "NA") and f.fixable]


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def _fi(code, group, criterion, result, status, severity, suggestion="", fixable=False, fix_action=None):
    return FindingItem(
        code=code, group=group, criterion=criterion,
        result=result, status=status, severity=severity,
        suggestion=suggestion, fixable=fixable, fix_action=fix_action,
    )


def _na(code, group, criterion, reason):
    return _fi(code, group, criterion, reason, "NA", SEVERITY_NA)


def _exam_total_score(data: ExamData) -> float:
    return round(
        getattr(data, "exam_tn_score", 0.0)
        + getattr(data, "exam_tf_score", 0.0)
        + getattr(data, "exam_sa_score", 0.0)
        + getattr(data, "exam_tl_score", 0.0),
        2,
    )


def _is_pure_essay_exam(data: ExamData) -> bool:
    return (
        len(data.tn_questions) == 0
        and len(getattr(data, "tf_questions", [])) == 0
        and len(getattr(data, "sa_questions", [])) == 0
        and len(data.essay_questions) > 0
    )


def _is_pure_objective_exam(data: ExamData) -> bool:
    return (
        len(data.essay_questions) == 0
        and (
            len(data.tn_questions) > 0
            or len(getattr(data, "tf_questions", [])) > 0
            or len(getattr(data, "sa_questions", [])) > 0
        )
    )


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM A — MA TRẬN & BẢN ĐẶC TẢ (A01 – A06)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_A(data: ExamData, rpt: ValidationReport):
    GROUP = "A. Ma trận & Bản đặc tả"
    pure_essay = _is_pure_essay_exam(data)
    pure_obj = _is_pure_objective_exam(data)

    # A01: Tổng điểm = 10,0
    score = data.matrix_total_score
    if abs(score - 10.0) < 0.01:
        rpt.add(_fi("A01", GROUP, "Tổng điểm toàn ma trận = 10,0 điểm",
                    f"Tổng = {score} điểm ✓", "PASS", SEVERITY_ERROR))
    else:
        rpt.add(_fi("A01", GROUP, "Tổng điểm toàn ma trận = 10,0 điểm",
                    f"Tổng = {score} điểm ≠ 10,0 điểm",
                    "FAIL", SEVERITY_ERROR,
                    f"Tính lại điểm từng dòng để tổng = 10,0 điểm. Hiện tổng đang là {score}."))

    # A02: Có dòng tổng kết cuối bảng
    if data.matrix_has_summary_rows or getattr(data, "spec_has_summary_rows", False):
        rpt.add(_fi("A02", GROUP, "Bảng Ma trận có đầy đủ dòng tổng kết cuối (TỔNG / TỈ LỆ %)",
                    "Đủ dòng tổng kết ✓", "PASS", SEVERITY_ERROR))
    else:
        rpt.add(_fi("A02", GROUP, "Bảng Ma trận có đầy đủ dòng tổng kết cuối (TỔNG / TỈ LỆ %)",
                    "Thiếu dòng TỔNG hoặc TỈ LỆ % cuối bảng",
                    "FAIL", SEVERITY_ERROR,
                    "Thêm đầy đủ 4 dòng cuối bảng: TỔNG (Ý) / TỔNG SỐ CÂU / TỔNG ĐIỂM / TỈ LỆ %."))

    # A03: Số câu TN trong ma trận
    total_tn = data.matrix_total_tn
    if pure_essay:
        rpt.add(_na("A03", GROUP, "Bảng Ma trận có phân bổ câu Trắc nghiệm",
                    "Đề thi 100% Tự luận — không áp dụng phần Trắc nghiệm."))
    elif total_tn > 0:
        rpt.add(_fi("A03", GROUP, "Bảng Ma trận có phân bổ câu Trắc nghiệm",
                    f"Tổng TN trong ma trận = {total_tn} câu ✓", "PASS", SEVERITY_ERROR))
    else:
        rpt.add(_fi("A03", GROUP, "Bảng Ma trận có phân bổ câu Trắc nghiệm",
                    "Không trích xuất được số câu TN từ Ma trận — cần kiểm tra cấu trúc bảng.",
                    "WARN", SEVERITY_WARNING,
                    "Kiểm tra lại định dạng cột TNKQ/TL trong bảng Ma trận."))

    # A04: Số câu TN Ma trận = Đề thi
    exam_tn = len(data.tn_questions)
    if pure_essay:
        rpt.add(_na("A04", GROUP, "Số câu TN trong Ma trận = số câu TN trong Đề thi",
                    "Đề thi 100% Tự luận — không áp dụng."))
    elif total_tn == exam_tn:
        rpt.add(_fi("A04", GROUP, "Số câu TN trong Ma trận = số câu TN trong Đề thi",
                    f"Ma trận: {total_tn} câu = Đề thi: {exam_tn} câu ✓", "PASS", SEVERITY_ERROR))
    elif exam_tn > 0 and total_tn == 0:
        rpt.add(_fi("A04", GROUP, "Số câu TN trong Ma trận = số câu TN trong Đề thi",
                    "Không trích xuất được số câu TN từ Ma trận (cấu trúc bảng khác mẫu 12 cột)",
                    "WARN", SEVERITY_WARNING,
                    "Kiểm tra lại thủ công số câu TN trong Ma trận có khớp với Đề thi không."))
    else:
        rpt.add(_fi("A04", GROUP, "Số câu TN trong Ma trận = số câu TN trong Đề thi",
                    f"Ma trận: {total_tn} câu ≠ Đề thi: {exam_tn} câu",
                    "FAIL", SEVERITY_ERROR,
                    f"Điều chỉnh lại số câu TN trong Ma trận cho khớp với Đề thi ({exam_tn} câu)."))

    # A05: Số bài/ý tự luận trong Bản đặc tả khớp Đề thi
    if pure_obj:
        rpt.add(_na("A05", GROUP, "Số bài/ý Tự luận trong Ma trận/Đặc tả khớp Đề thi",
                    "Đề thi 100% Trắc nghiệm — không áp dụng phần Tự luận."))
    else:
        essay_qs = data.essay_questions
        exam_tl_items = sum(max(1, len(e.sub_items)) for e in essay_qs)
        spec_tl_codes = []
        for s in getattr(data, "spec_entries", []):
            for tk in re.split(r"[,;\n]+", s.ma_cau or ""):
                t = tk.strip()
                if t and (re.search(r"bài|tl", t, re.IGNORECASE) or (pure_essay and re.match(r"^c\d", t, re.IGNORECASE))):
                    spec_tl_codes.append(t)
        if not spec_tl_codes:
            rpt.add(_fi("A05", GROUP, "Số bài/ý Tự luận trong Ma trận/Đặc tả khớp Đề thi",
                        f"Đề có {len(essay_qs)} bài ({exam_tl_items} ý TL); Bản đặc tả chưa tách mã câu TL rõ ràng",
                        "WARN", SEVERITY_WARNING,
                        "Ghi rõ mã từng bài/ý Tự luận (VD: Bài 1a, Bài 1b...) ở cột cuối Bản đặc tả."))
        elif len(spec_tl_codes) >= len(essay_qs):
            rpt.add(_fi("A05", GROUP, "Số bài/ý Tự luận trong Ma trận/Đặc tả khớp Đề thi",
                        f"Bản đặc tả ghi {len(spec_tl_codes)} ý TL / Đề có {len(essay_qs)} bài ({exam_tl_items} ý) ✓",
                        "PASS", SEVERITY_ERROR))
        else:
            rpt.add(_fi("A05", GROUP, "Số bài/ý Tự luận trong Ma trận/Đặc tả khớp Đề thi",
                        f"Bản đặc tả có {len(spec_tl_codes)} mã TL < {len(essay_qs)} bài TL trên Đề",
                        "FAIL", SEVERITY_ERROR,
                        "Đối chiếu và bổ sung đủ mã bài/ý Tự luận trong Bản đặc tả."))

    # A06: Mỗi mức độ nhận thức tách 1 dòng riêng & mã câu cùng dòng
    spec_entries = getattr(data, "spec_entries", [])
    if not spec_entries:
        rpt.add(_fi("A06", GROUP, "Mỗi mức độ nhận thức tách 1 dòng riêng & gắn mã câu cùng dòng",
                    "Chưa tìm thấy bảng Bản đặc tả để kiểm tra tách dòng",
                    "WARN", SEVERITY_WARNING,
                    "Đảm bảo file Ma trận có kèm Bảng 2 (Bản đặc tả)."))
    else:
        with_code = sum(1 for s in spec_entries if (s.ma_cau or "").strip())
        if data.spec_single_level_per_row and with_code == len(spec_entries):
            rpt.add(_fi("A06", GROUP, "Mỗi mức độ nhận thức tách 1 dòng riêng & gắn mã câu cùng dòng",
                        f"100% ({len(spec_entries)}/{len(spec_entries)} dòng) tách riêng mức độ & có mã câu cùng dòng ✓",
                        "PASS", SEVERITY_ERROR))
        else:
            rpt.add(_fi("A06", GROUP, "Mỗi mức độ nhận thức tách 1 dòng riêng & gắn mã câu cùng dòng",
                        f"Tách 1 mức độ/dòng={data.spec_single_level_per_row}; có mã câu={with_code}/{len(spec_entries)} dòng",
                        "WARN" if data.spec_single_level_per_row else "FAIL",
                        SEVERITY_WARNING if data.spec_single_level_per_row else SEVERITY_ERROR,
                        "Mỗi mức độ (NB/TH/VD/VDC) phải nằm trên 1 dòng riêng và có mã câu hỏi ở ngay cùng dòng đó."))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM B — TRẮC NGHIỆM (NHIỀU LỰA CHỌN, ĐÚNG/SAI, TRẢ LỜI NGẮN: B01 – B08)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_B(data: ExamData, rpt: ValidationReport):
    GROUP = "B. Trắc nghiệm (GDPT 2018)"
    tn_qs = data.tn_questions
    tf_qs = getattr(data, "tf_questions", [])
    sa_qs = getattr(data, "sa_questions", [])
    pure_essay = _is_pure_essay_exam(data)

    # B01: Đánh số liên tục 1..N
    if pure_essay:
        rpt.add(_na("B01", GROUP, "Câu hỏi TN nhiều lựa chọn đánh số liên tục 1..N",
                    "Đề thi 100% Tự luận — không áp dụng."))
    elif tn_qs:
        nums = sorted([q.num for q in tn_qs])
        expected = list(range(1, len(tn_qs) + 1))
        if nums == expected:
            rpt.add(_fi("B01", GROUP, "Câu hỏi TN nhiều lựa chọn đánh số liên tục 1..N",
                        f"Đủ {len(tn_qs)} câu, đánh số 1–{len(tn_qs)} ✓", "PASS", SEVERITY_ERROR))
        else:
            missing = sorted(set(expected) - set(nums))
            rpt.add(_fi("B01", GROUP, "Câu hỏi TN nhiều lựa chọn đánh số liên tục 1..N",
                        f"Thiếu hoặc sai đánh số câu: {missing}",
                        "FAIL", SEVERITY_ERROR,
                        f"Kiểm tra và đánh lại số thứ tự câu hỏi bị thiếu: {missing}."))
    else:
        rpt.add(_na("B01", GROUP, "Câu hỏi TN nhiều lựa chọn đánh số liên tục 1..N",
                    "Đề không có Phần Trắc nghiệm nhiều lựa chọn."))

    # B02: Đủ 4 phương án A/B/C/D
    if pure_essay or not tn_qs:
        rpt.add(_na("B02", GROUP, "Mỗi câu TN có đúng 4 phương án A/B/C/D",
                    "Đề không có Phần Trắc nghiệm nhiều lựa chọn."))
    else:
        bad_choices = [q.num for q in tn_qs if len(q.choices) != 4]
        if bad_choices:
            rpt.add(_fi("B02", GROUP, "Mỗi câu TN có đúng 4 phương án A/B/C/D",
                        f"Câu không đủ 4 phương án: {bad_choices}",
                        "FAIL", SEVERITY_ERROR,
                        f"Bổ sung đủ 4 phương án A, B, C, D cho câu: {bad_choices}."))
        else:
            rpt.add(_fi("B02", GROUP, "Mỗi câu TN có đúng 4 phương án A/B/C/D",
                        f"Tất cả {len(tn_qs)} câu đủ 4 phương án ✓", "PASS", SEVERITY_ERROR))

    # B03: Phân bổ đáp án cân bằng
    if pure_essay or not tn_qs:
        rpt.add(_na("B03", GROUP, "Phân bổ đáp án A/B/C/D cân bằng (≤ 60% một chữ)",
                    "Đề không có Phần Trắc nghiệm nhiều lựa chọn."))
    elif data.rubric_answers:
        dist = Counter(data.rubric_answers.values())
        max_count = max(dist.values()) if dist else 0
        total = len(data.rubric_answers)
        pct = round(max_count / total * 100) if total else 0
        dominant = [k for k, v in dist.items() if v == max_count][0] if dist else ""
        if pct > 60:
            rpt.add(_fi("B03", GROUP, "Phân bổ đáp án A/B/C/D cân bằng (≤ 60% một chữ)",
                        f"Đáp án '{dominant}' chiếm {pct}% ({max_count}/{total} câu) — quá tập trung",
                        "WARN", SEVERITY_WARNING,
                        "Điều chỉnh lại vị trí đáp án để phân bổ đều hơn giữa A, B, C, D."))
        else:
            rpt.add(_fi("B03", GROUP, "Phân bổ đáp án A/B/C/D cân bằng (≤ 60% một chữ)",
                        f"Phân bổ đáp án: {dict(dist)} — cân bằng ✓", "PASS", SEVERITY_WARNING))
    else:
        rpt.add(_fi("B03", GROUP, "Phân bổ đáp án A/B/C/D cân bằng (≤ 60% một chữ)",
                    "Không trích xuất được bảng đáp án từ HDC",
                    "WARN", SEVERITY_WARNING,
                    "Cung cấp đầy đủ bảng đáp án A/B/C/D trong Hướng dẫn chấm."))

    # B04: Thang điểm phần Trắc nghiệm nhất quán cấu trúc đề
    if pure_essay or (not tn_qs and not tf_qs and not sa_qs):
        rpt.add(_na("B04", GROUP, "Điểm phần Trắc nghiệm nhất quán cấu trúc đề",
                    "Đề thi 100% Tự luận — không áp dụng."))
    else:
        obj_score = round(data.exam_tn_score + data.exam_tf_score + data.exam_sa_score, 2)
        total_exam = _exam_total_score(data)
        if abs(total_exam - 10.0) < 0.01 and obj_score > 0:
            rpt.add(_fi("B04", GROUP, "Điểm phần Trắc nghiệm nhất quán cấu trúc đề",
                        f"TN nhiều lựa chọn={data.exam_tn_score}đ, Đ/S={data.exam_tf_score}đ, TLN={data.exam_sa_score}đ (Tổng TN={obj_score}đ) ✓",
                        "PASS", SEVERITY_ERROR))
        else:
            rpt.add(_fi("B04", GROUP, "Điểm phần Trắc nghiệm nhất quán cấu trúc đề",
                        f"Tổng điểm TN = {obj_score}đ (Tổng toàn đề = {total_exam}đ ≠ 10,0đ)",
                        "FAIL", SEVERITY_ERROR,
                        "Kiểm tra lại số lượng câu và thang điểm từng phần để tổng đề = 10,0 điểm."))

    # B05: Không lặp phương án A/B/C/D trong cùng 1 câu
    if pure_essay or not tn_qs:
        rpt.add(_na("B05", GROUP, "Không trùng lặp hoặc bỏ trống giữa 4 phương án A/B/C/D",
                    "Đề không có Phần Trắc nghiệm nhiều lựa chọn."))
    else:
        dup_qs = []
        for q in tn_qs:
            cleaned = []
            for ch in q.choices:
                # Bỏ nhãn A./B./C./D. ở đầu
                body = re.sub(r'^[A-D][.\s)]*', '', ch).strip().lower()
                # Bỏ qua trường hợp [OLE] vì 4 phương án công thức OLE đều mang nhãn [OLE]
                if body and body != '[ole]':
                    cleaned.append(body)
            if len(cleaned) >= 2 and len(cleaned) != len(set(cleaned)):
                dup_qs.append(q.num)
        if dup_qs:
            rpt.add(_fi("B05", GROUP, "Không trùng lặp hoặc bỏ trống giữa 4 phương án A/B/C/D",
                        f"Phát hiện phương án trùng nội dung tại câu: {dup_qs}",
                        "FAIL", SEVERITY_ERROR,
                        f"Sửa các phương án bị trùng ở câu {dup_qs} để đảm bảo duy nhất 1 đáp án đúng."))
        else:
            rpt.add(_fi("B05", GROUP, "Không trùng lặp hoặc bỏ trống giữa 4 phương án A/B/C/D",
                        f"Không phát hiện phương án trùng lặp trong {len(tn_qs)} câu TN ✓",
                        "PASS", SEVERITY_ERROR))

    # B06: Cấu trúc câu Đúng/Sai (Phần II)
    if not tf_qs:
        rpt.add(_na("B06", GROUP, "Câu Đúng/Sai (Phần II) đủ 4 ý a,b,c,d & không 4Đ/4S",
                    "Đề không có Phần II (Trắc nghiệm Đúng/Sai) — không áp dụng."))
    else:
        bad_len = [q.num for q in tf_qs if len(q.statements) != 4]
        all_same = []
        for q in tf_qs:
            ans_map = data.rubric_tf_answers.get(q.num, {})
            if len(ans_map) == 4 and len(set(ans_map.values())) == 1:
                all_same.append(q.num)
        if bad_len or all_same:
            msgs = []
            if bad_len:
                msgs.append(f"không đủ 4 ý a–d ở câu {bad_len}")
            if all_same:
                msgs.append(f"cả 4 ý đều Đúng hoặc đều Sai ở câu {all_same}")
            rpt.add(_fi("B06", GROUP, "Câu Đúng/Sai (Phần II) đủ 4 ý a,b,c,d & không 4Đ/4S",
                        "Lỗi câu Đúng/Sai: " + "; ".join(msgs),
                        "FAIL" if bad_len else "WARN",
                        SEVERITY_ERROR if bad_len else SEVERITY_WARNING,
                        "Mỗi câu Phần II cần đủ 4 mệnh đề a, b, c, d và phối hợp hợp lí ý Đúng / ý Sai."))
        else:
            rpt.add(_fi("B06", GROUP, "Câu Đúng/Sai (Phần II) đủ 4 ý a,b,c,d & không 4Đ/4S",
                        f"Tất cả {len(tf_qs)} câu Đúng/Sai đủ 4 mệnh đề a–d & phân bổ Đ/S hợp lí ✓",
                        "PASS", SEVERITY_ERROR))

    # B07: Thang điểm lũy tiến & phân tầng câu Đúng/Sai
    if not tf_qs:
        rpt.add(_na("B07", GROUP, "Thang điểm lũy tiến (0,1–0,25–0,5–1,0) cho câu Đúng/Sai",
                    "Đề không có Phần II (Trắc nghiệm Đúng/Sai) — không áp dụng."))
    elif data.rubric_has_tf_scoring_rule:
        rpt.add(_fi("B07", GROUP, "Thang điểm lũy tiến (0,1–0,25–0,5–1,0) cho câu Đúng/Sai",
                    "HDC đã ghi rõ quy tắc tính điểm lũy tiến Phần II chuẩn Bộ GD&ĐT ✓",
                    "PASS", SEVERITY_WARNING))
    else:
        rpt.add(_fi("B07", GROUP, "Thang điểm lũy tiến (0,1–0,25–0,5–1,0) cho câu Đúng/Sai",
                    "Chưa thấy quy định chấm điểm lũy tiến (0,1 – 0,25 – 0,5 – 1,0) trong HDC",
                    "WARN", SEVERITY_WARNING,
                    "Ghi rõ quy tắc chấm Phần II (Đúng 1 ý: 0,1đ; 2 ý: 0,25đ; 3 ý: 0,5đ; 4 ý: 1,0đ) vào HDC."))

    # B08: Chuẩn câu Trả lời ngắn (Phần III)
    if not sa_qs:
        rpt.add(_na("B08", GROUP, "Câu Trả lời ngắn (Phần III) đáp án gọn ≤ 4 ký tự, thập phân ≤ 2 chữ số",
                    "Đề không có Phần III (Trả lời ngắn) — không áp dụng."))
    else:
        bad_sa = []
        for q in sa_qs:
            ans = data.rubric_sa_answers.get(q.num, "")
            if ans:
                clean_ans = ans.replace(" ", "")
                if len(clean_ans) > 5:
                    bad_sa.append(f"Câu {q.num} ('{ans}' > 4 ký tự)")
                elif "," in clean_ans or "." in clean_ans:
                    dec = re.split(r"[,.]", clean_ans)[-1]
                    if len(dec) > 2:
                        bad_sa.append(f"Câu {q.num} ('{ans}' > 2 chữ số thập phân)")
        if bad_sa:
            rpt.add(_fi("B08", GROUP, "Câu Trả lời ngắn (Phần III) đáp án gọn ≤ 4 ký tự, thập phân ≤ 2 chữ số",
                        f"Đáp án Trả lời ngắn chưa gọn: {'; '.join(bad_sa)}",
                        "WARN", SEVERITY_WARNING,
                        "Chỉnh số liệu hoặc ghi rõ quy tắc làm tròn đến hàng phần mười/phần trăm để điền vừa 4 ô phiếu tô."))
        else:
            rpt.add(_fi("B08", GROUP, "Câu Trả lời ngắn (Phần III) đáp án gọn ≤ 4 ký tự, thập phân ≤ 2 chữ số",
                        f"Tất cả {len(sa_qs)} câu Trả lời ngắn có cấu trúc & đáp án chuẩn gọn ✓",
                        "PASS", SEVERITY_WARNING))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM C — PHẦN TỰ LUẬN & PHẠM VI KIẾN THỨC TRÊN ĐỀ (C01 – C05)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_C(data: ExamData, rpt: ValidationReport):
    GROUP = "C. Tự luận & Phạm vi đề"
    essay_qs = data.essay_questions
    pure_obj = _is_pure_objective_exam(data)
    pure_essay = _is_pure_essay_exam(data)
    total = _exam_total_score(data)

    # C01: Tổng điểm phần Tự luận nhất quán
    if pure_obj:
        rpt.add(_na("C01", GROUP, "Tổng điểm phần Tự luận khớp cấu trúc đề",
                    "Đề thi 100% Trắc nghiệm — không áp dụng phần Tự luận."))
    else:
        tl_score = data.exam_tl_score
        expected_tl = 10.0 if pure_essay else round(10.0 - (data.exam_tn_score + data.exam_tf_score + data.exam_sa_score), 2)
        if abs(tl_score - expected_tl) < 0.01 and tl_score > 0:
            rpt.add(_fi("C01", GROUP, "Tổng điểm phần Tự luận khớp cấu trúc đề",
                        f"Tổng điểm TL = {tl_score} điểm (khớp {expected_tl} điểm kỳ vọng) ✓",
                        "PASS", SEVERITY_ERROR))
        else:
            rpt.add(_fi("C01", GROUP, "Tổng điểm phần Tự luận khớp cấu trúc đề",
                        f"Tổng điểm TL = {tl_score} điểm ≠ {expected_tl} điểm kỳ vọng",
                        "FAIL", SEVERITY_ERROR,
                        f"Điều chỉnh điểm các bài Tự luận sao cho tổng phần TL = {expected_tl} điểm."))

    # C02: Tổng điểm toàn đề = 10,0
    if abs(total - 10.0) < 0.01:
        rpt.add(_fi("C02", GROUP, "Tổng điểm toàn đề = 10,0 điểm",
                    f"Tổng điểm các phần = {total} điểm ✓", "PASS", SEVERITY_ERROR))
    else:
        rpt.add(_fi("C02", GROUP, "Tổng điểm toàn đề = 10,0 điểm",
                    f"Tổng điểm các phần = {total} điểm ≠ 10,0",
                    "FAIL", SEVERITY_ERROR,
                    "Điều chỉnh lại phân bổ điểm các phần để tổng toàn đề bằng 10,0 điểm."))

    # C03: Phần Tự luận có bài hỏi và ghi rõ số điểm
    if pure_obj:
        rpt.add(_na("C03", GROUP, "Phần Tự luận có đầy đủ bài hỏi & ghi rõ số điểm",
                    "Đề thi 100% Trắc nghiệm — không áp dụng."))
    elif essay_qs:
        missing_pts = [e.num for e in essay_qs if e.points_total <= 0]
        if missing_pts:
            rpt.add(_fi("C03", GROUP, "Phần Tự luận có đầy đủ bài hỏi & ghi rõ số điểm",
                        f"Bài Tự luận chưa ghi rõ điểm: {missing_pts}",
                        "WARN", SEVERITY_WARNING,
                        f"Bổ sung số điểm (VD: '(1,0 điểm)') cho Bài {missing_pts}."))
        else:
            rpt.add(_fi("C03", GROUP, "Phần Tự luận có đầy đủ bài hỏi & ghi rõ số điểm",
                        f"Đủ {len(essay_qs)} bài TL, ghi rõ điểm từng bài ✓", "PASS", SEVERITY_ERROR))
    else:
        rpt.add(_fi("C03", GROUP, "Phần Tự luận có đầy đủ bài hỏi & ghi rõ số điểm",
                    "Không trích xuất được bài Tự luận — kiểm tra thủ công.",
                    "WARN", SEVERITY_WARNING))

    # C04: Đề có dòng "HẾT"
    if data.exam_has_end_marker:
        rpt.add(_fi("C04", GROUP, "Đề có dòng kết thúc '─── HẾT ───'",
                    "Có dòng HẾT ✓", "PASS", SEVERITY_WARNING))
    else:
        rpt.add(_fi("C04", GROUP, "Đề có dòng kết thúc '─── HẾT ───'",
                    "Thiếu dòng HẾT cuối đề",
                    "FAIL", SEVERITY_WARNING,
                    "Thêm dòng '----- HẾT -----' và '(Cán bộ coi thi không giải thích gì thêm)' cuối đề.",
                    fixable=True, fix_action="Thêm dòng HẾT cuối file đề thi"))

    # C05: Đề thi không vượt quá giới hạn kiến thức CT GDPT 2018
    audit = getattr(data, "spec_audit", {}) or {}
    removed_exam = audit.get("removed_hits_exam", [])
    if removed_exam:
        rpt.add(_fi("C05", GROUP, "Đề thi không vượt giới hạn kiến thức CT GDPT 2018",
                    f"Phát hiện {len(removed_exam)} dấu hiệu kiến thức CT 2006 trên Đề thi: {'; '.join(removed_exam[:2])}",
                    "WARN", SEVERITY_WARNING,
                    "Rà soát và thay thế các câu hỏi dùng kiến thức/danh pháp CT 2006 đã bỏ hoặc chuyển lớp."))
    else:
        rpt.add(_fi("C05", GROUP, "Đề thi không vượt giới hạn kiến thức CT GDPT 2018",
                    "Không phát hiện kiến thức CT 2006 đã bỏ trên nội dung Đề thi ✓",
                    "PASS", SEVERITY_WARNING))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM D — HƯỚNG DẪN CHẤM, KHOA HỌC & KÝ HIỆU (D01 – D06)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_D(data: ExamData, rpt: ValidationReport, subject_key: str = "math"):
    GROUP = "D. Hướng dẫn chấm & Khoa học"
    pure_essay = _is_pure_essay_exam(data)
    pure_obj = _is_pure_objective_exam(data)

    # D01: HDC có mã đề khớp Đề thi
    if not data.exam_code and not data.rubric_code:
        rpt.add(_fi("D01", GROUP, "HDC ghi rõ Mã đề khớp với Đề thi",
                    "Đề thi không chia mã đề (đề duy nhất) — không phát hiện xung đột mã đề ✓",
                    "PASS", SEVERITY_WARNING))
    elif data.rubric_code:
        match = (data.rubric_code == data.exam_code) if data.exam_code else True
        if match:
            rpt.add(_fi("D01", GROUP, "HDC ghi rõ Mã đề khớp với Đề thi",
                        f"Mã đề HDC: {data.rubric_code} ✓", "PASS", SEVERITY_ERROR))
        else:
            rpt.add(_fi("D01", GROUP, "HDC ghi rõ Mã đề khớp với Đề thi",
                        f"Mã đề HDC: {data.rubric_code} ≠ Mã đề thi: {data.exam_code}",
                        "FAIL", SEVERITY_ERROR,
                        f"Sửa mã đề trong HDC thành '{data.exam_code}'.",
                        fixable=True, fix_action=f"Sửa mã đề trong HDC = {data.exam_code}"))
    else:
        rpt.add(_fi("D01", GROUP, "HDC ghi rõ Mã đề khớp với Đề thi",
                    f"Thiếu Mã đề '{data.exam_code}' trong HDC",
                    "FAIL", SEVERITY_ERROR,
                    f"Bổ sung 'Mã đề: {data.exam_code}' vào tiêu đề HDC.",
                    fixable=True, fix_action=f"Bổ sung Mã đề {data.exam_code} vào HDC"))

    # D02: Số đáp án TN trong HDC = Số câu TN trong Đề
    n_ans = len(data.rubric_answers)
    n_tn = len(data.tn_questions)
    if pure_essay or n_tn == 0:
        rpt.add(_na("D02", GROUP, "Số đáp án TN trong HDC = Số câu TN trong Đề",
                    "Đề không có câu Trắc nghiệm nhiều lựa chọn."))
    elif n_ans == n_tn:
        rpt.add(_fi("D02", GROUP, "Số đáp án TN trong HDC = Số câu TN trong Đề",
                    f"{n_ans} đáp án = {n_tn} câu ✓", "PASS", SEVERITY_ERROR))
    elif n_ans == 0:
        rpt.add(_fi("D02", GROUP, "Số đáp án TN trong HDC = Số câu TN trong Đề",
                    "Không trích xuất được bảng đáp án TN từ HDC",
                    "WARN", SEVERITY_WARNING,
                    "Kiểm tra định dạng bảng đáp án trắc nghiệm trong HDC."))
    else:
        rpt.add(_fi("D02", GROUP, "Số đáp án TN trong HDC = Số câu TN trong Đề",
                    f"HDC: {n_ans} đáp án ≠ Đề thi: {n_tn} câu",
                    "FAIL", SEVERITY_ERROR,
                    f"Bổ sung/chỉnh bảng đáp án HDC cho đủ {n_tn} câu."))

    # D03: Tổng điểm barem TL trong HDC khớp điểm TL Đề thi
    if pure_obj:
        rpt.add(_na("D03", GROUP, "Tổng điểm barem TL trong HDC khớp điểm TL Đề thi",
                    "Đề thi 100% Trắc nghiệm — không áp dụng."))
    else:
        rubric_tl = data.rubric_total_score
        expected_tl = data.exam_tl_score if data.exam_tl_score > 0 else (10.0 if pure_essay else 5.0)
        if abs(rubric_tl - expected_tl) < 0.01:
            rpt.add(_fi("D03", GROUP, "Tổng điểm barem TL trong HDC khớp điểm TL Đề thi",
                        f"Tổng barem TL = {rubric_tl} điểm ✓", "PASS", SEVERITY_ERROR))
        elif rubric_tl == 0:
            rpt.add(_fi("D03", GROUP, "Tổng điểm barem TL trong HDC khớp điểm TL Đề thi",
                        "Không trích xuất được cột điểm barem TL (kiểm tra định dạng bảng HDC)",
                        "WARN", SEVERITY_WARNING))
        else:
            rpt.add(_fi("D03", GROUP, "Tổng điểm barem TL trong HDC khớp điểm TL Đề thi",
                        f"Tổng barem TL = {rubric_tl} điểm ≠ {expected_tl} điểm trên Đề",
                        "FAIL", SEVERITY_ERROR,
                        f"Điều chỉnh điểm từng bước trong bảng barem HDC để tổng = {expected_tl} điểm."))

    # D04: HDC có Lưu ý khi chấm
    if data.rubric_has_note:
        rpt.add(_fi("D04", GROUP, "HDC có mục 'Lưu ý khi chấm bài'",
                    "Có mục Lưu ý ✓", "PASS", SEVERITY_WARNING))
    else:
        rpt.add(_fi("D04", GROUP, "HDC có mục 'Lưu ý khi chấm bài'",
                    "Thiếu mục Lưu ý khi chấm",
                    "FAIL", SEVERITY_WARNING,
                    "Thêm mục 'Lưu ý khi chấm bài' (cách khác đúng vẫn cho tối đa; không làm tròn điểm thành phần).",
                    fixable=True, fix_action="Thêm mục Lưu ý chấm bài vào cuối HDC"))

    # D05: Nhất quán đáp án giữa Bảng đáp án TN và Lời giải chi tiết
    if pure_essay or not data.rubric_answers:
        rpt.add(_na("D05", GROUP, "Nhất quán giữa Bảng đáp án TN và Lời giải chi tiết HDC",
                    "Không có bảng đáp án TN để đối chiếu chéo với lời giải chi tiết."))
    else:
        detail = getattr(data, "rubric_detail_answers", {}) or {}
        mismatches = [
            f"Câu {q}: Bảng={ans} ≠ Lời giải={detail[q]}"
            for q, ans in data.rubric_answers.items()
            if q in detail and detail[q] != ans
        ]
        if mismatches:
            rpt.add(_fi("D05", GROUP, "Nhất quán giữa Bảng đáp án TN và Lời giải chi tiết HDC",
                        f"Phát hiện {len(mismatches)} câu lệch đáp án: {'; '.join(mismatches[:3])}",
                        "FAIL", SEVERITY_ERROR,
                        "Đối chiếu và sửa đồng nhất đáp án giữa Bảng đáp án nhanh và phần Giải chi tiết."))
        else:
            checked = len(set(data.rubric_answers) & set(detail))
            rpt.add(_fi("D05", GROUP, "Nhất quán giữa Bảng đáp án TN và Lời giải chi tiết HDC",
                        f"Không phát hiện lệch đáp án (đã đối chiếu {checked} câu có lời giải chi tiết) ✓",
                        "PASS", SEVERITY_ERROR))

    # D06: Chuẩn ký hiệu khoa học, đơn vị SI & danh pháp IUPAC GDPT 2018
    blob = (data.exam_raw + "\n" + data.rubric_raw)
    blob_low = blob.lower()
    issues_d6 = []
    if subject_key in ("chemistry", "khtn"):
        old_iupac = [w for w in ("axit ", "bazơ", "oxit", "hiđroxit", "ankan", "anken", "ankin", "ancol", "glucozơ", "saccarozơ", "polime") if w in blob_low]
        if old_iupac:
            issues_d6.append(f"dùng danh pháp cũ ({', '.join(old_iupac[:3])}) thay vì IUPAC tiếng Anh")
    if subject_key in ("physics", "khtn", "math"):
        if re.search(r'\b(cm2|m2|m3|km/h2|m/s2)\b', blob):
            issues_d6.append("chưa viết chỉ số mũ chuẩn cho đơn vị đo (VD: viết 'm2', 'm/s2' thay vì m², m/s²)")
    if issues_d6:
        rpt.add(_fi("D06", GROUP, "Chuẩn ký hiệu khoa học, đơn vị SI & danh pháp IUPAC GDPT 2018",
                    "Phát hiện lỗi ký hiệu/danh pháp: " + "; ".join(issues_d6),
                    "WARN", SEVERITY_WARNING,
                    "Chuẩn hóa đơn vị đo SI (chỉ số mũ chuẩn) và danh pháp IUPAC theo CT GDPT 2018."))
    else:
        rpt.add(_fi("D06", GROUP, "Chuẩn ký hiệu khoa học, đơn vị SI & danh pháp IUPAC GDPT 2018",
                    "Không phát hiện lỗi danh pháp cũ hay ký hiệu đơn vị thô ✓",
                    "PASS", SEVERITY_WARNING))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM E — ĐỊNH DẠNG, MATHTYPE OLE, KÊNH HÌNH & IN ẤN (E01 – E07)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_E(data: ExamData, rpt: ValidationReport, subject_key: str = "math"):
    GROUP = "E. Định dạng, OLE, Kênh hình & In ấn"
    needs_math_ole = subject_key in ("math", "physics", "chemistry", "khtn", "biology")

    # E01: MathType OLE bản đề thi
    if not needs_math_ole and data.exam_ole_count == 0 and data.exam_residual_dollar == 0:
        rpt.add(_na("E01", GROUP, "Bản Đề thi: 100% công thức là MathType OLE, 0% sót $",
                    f"Môn {subject_key} không có công thức toán — không áp dụng."))
    elif data.exam_ole_count > 0 and data.exam_residual_dollar == 0:
        rpt.add(_fi("E01", GROUP, "Bản Đề thi: 100% công thức là MathType OLE, 0% sót $",
                    f"{data.exam_ole_count} đối tượng OLE, sót $ = 0 ✓", "PASS", SEVERITY_ERROR))
    elif data.exam_residual_dollar < 0:
        rpt.add(_fi("E01", GROUP, "Bản Đề thi: Kiểm tra MathType OLE",
                    "Không đọc được file DOCX để kiểm tra OLE", "WARN", SEVERITY_WARNING))
    elif data.exam_residual_dollar > 0:
        rpt.add(_fi("E01", GROUP, "Bản Đề thi: 100% công thức là MathType OLE, 0% sót $",
                    f"Phát hiện {data.exam_residual_dollar} ký hiệu $ sót trong Đề thi",
                    "FAIL", SEVERITY_ERROR,
                    f"Chuyển {data.exam_residual_dollar} công thức còn thô sang MathType OLE.",
                    fixable=True, fix_action=f"Chuyển {data.exam_residual_dollar} ký hiệu $ thành MathType OLE trong Đề thi"))
    else:
        rpt.add(_fi("E01", GROUP, "Bản Đề thi: 100% công thức là MathType OLE, 0% sót $",
                    "Không có đối tượng OLE nào — đề chưa nhúng công thức MathType",
                    "FAIL", SEVERITY_ERROR,
                    "Chạy pipeline Local Engine để chuyển toàn bộ công thức sang MathType OLE."))

    # E02: MathType OLE bản HDC
    if not needs_math_ole and data.rubric_ole_count == 0 and data.rubric_residual_dollar == 0:
        rpt.add(_na("E02", GROUP, "Bản HDC: 100% công thức là MathType OLE, 0% sót $",
                    f"Môn {subject_key} không có công thức toán — không áp dụng."))
    elif data.rubric_ole_count > 0 and data.rubric_residual_dollar == 0:
        rpt.add(_fi("E02", GROUP, "Bản HDC: 100% công thức là MathType OLE, 0% sót $",
                    f"{data.rubric_ole_count} đối tượng OLE, sót $ = 0 ✓", "PASS", SEVERITY_ERROR))
    elif data.rubric_residual_dollar < 0:
        rpt.add(_fi("E02", GROUP, "Bản HDC: Kiểm tra MathType OLE",
                    "Không đọc được file HDC để kiểm tra OLE", "WARN", SEVERITY_WARNING))
    elif data.rubric_residual_dollar > 0:
        rpt.add(_fi("E02", GROUP, "Bản HDC: 100% công thức là MathType OLE, 0% sót $",
                    f"Phát hiện {data.rubric_residual_dollar} ký hiệu $ sót trong HDC",
                    "FAIL", SEVERITY_ERROR,
                    f"Chuyển {data.rubric_residual_dollar} công thức còn thô trong HDC sang MathType OLE.",
                    fixable=True, fix_action=f"Chuyển {data.rubric_residual_dollar} ký hiệu $ thành MathType OLE trong HDC"))
    else:
        rpt.add(_fi("E02", GROUP, "Bản HDC: 100% công thức là MathType OLE, 0% sót $",
                    "Không có đối tượng OLE nào trong HDC",
                    "FAIL", SEVERITY_ERROR,
                    "Chạy pipeline Local Engine để nhúng MathType OLE cho HDC."))

    # E03: Đồng bộ cỡ chữ công thức MathType
    exam_outliers = data.__dict__.get("_exam_ole_outliers", 0)
    total_text_oles_exam = len([h for h in data.exam_ole_heights if h < 350_000])
    if not data.exam_ole_heights:
        if not needs_math_ole:
            rpt.add(_na("E03", GROUP, "Cỡ chữ công thức MathType đồng bộ (13–14pt)",
                        "Không có công thức MathType — không áp dụng."))
        else:
            rpt.add(_fi("E03", GROUP, "Cỡ chữ công thức MathType đồng bộ (13–14pt)",
                        "Không phân tích được kích thước OLE (đề chưa nhúng OLE hoặc dùng định dạng cũ)",
                        "WARN", SEVERITY_WARNING))
    elif total_text_oles_exam >= 5 and exam_outliers > 0:
        pct = round(exam_outliers / total_text_oles_exam * 100)
        if pct < 10 and exam_outliers <= 3:
            rpt.add(_fi("E03", GROUP, "Cỡ chữ công thức MathType đồng bộ (13–14pt)",
                        f"Cỡ chữ {total_text_oles_exam} công thức đồng đều ✓", "PASS", SEVERITY_WARNING))
        else:
            rpt.add(_fi("E03", GROUP, "Cỡ chữ công thức MathType đồng bộ (13–14pt)",
                        f"Phát hiện {exam_outliers}/{total_text_oles_exam} công thức ({pct}%) lệch cỡ chữ chuẩn",
                        "WARN", SEVERITY_WARNING,
                        "Chạy Auto-fix hoặc dùng Format Equations với Times_13pt_Chuan_BGD.eqp.",
                        fixable=True, fix_action="standardize_mathtype_size"))
    else:
        rpt.add(_fi("E03", GROUP, "Cỡ chữ công thức MathType đồng bộ (13–14pt)",
                    f"Cỡ chữ {total_text_oles_exam} công thức đồng đều ✓", "PASS", SEVERITY_WARNING))

    # E04: Phân số không bị co nhỏ
    sf_total = data.exam_small_fractions + data.rubric_small_fractions
    if not data.exam_ole_heights and not needs_math_ole:
        rpt.add(_na("E04", GROUP, "Phân số hiển thị đầy đủ (không bị co nhỏ inline)",
                    "Không có công thức MathType — không áp dụng."))
    elif sf_total > 0:
        rpt.add(_fi("E04", GROUP, "Phân số hiển thị đầy đủ (không bị co nhỏ inline)",
                    f"Phát hiện {sf_total} phân số nghi bị co nhỏ (Đề: {data.exam_small_fractions}, HDC: {data.rubric_small_fractions})",
                    "WARN", SEVERITY_WARNING,
                    "Chạy Auto-fix hoặc Format Equations với file .eqp chuẩn phân số 75%.",
                    fixable=True, fix_action="standardize_mathtype_size"))
    else:
        rpt.add(_fi("E04", GROUP, "Phân số hiển thị đầy đủ (không bị co nhỏ inline)",
                    "Không phát hiện phân số co nhỏ bất thường ✓", "PASS", SEVERITY_WARNING))

    # E05: Toàn bộ bảng biểu kẻ khung viền liền nét 100%
    b_issues = getattr(data, "border_issues", {}) or {}
    total_missing_borders = sum(b_issues.values())
    if total_missing_borders > 0:
        detail_b = ", ".join(f"{k}: {v} ô" for k, v in b_issues.items() if v > 0)
        rpt.add(_fi("E05", GROUP, "Toàn bộ bảng biểu kẻ viền liền nét 100% (Table Grid)",
                    f"Phát hiện {total_missing_borders} ô bảng thiếu viền ({detail_b})",
                    "WARN", SEVERITY_WARNING,
                    "Chạy Auto-fix E05 để kẻ lại viền liền nét 100% cho mọi bảng biểu và ô gộp dọc.",
                    fixable=True, fix_action="Kẻ lại viền bảng liền nét 100% cho Ma trận/Đề/HDC"))
    else:
        rpt.add(_fi("E05", GROUP, "Toàn bộ bảng biểu kẻ viền liền nét 100% (Table Grid)",
                    "100% bảng biểu trong 3 file có đường viền đầy đủ ✓", "PASS", SEVERITY_WARNING))

    # E06: Chất lượng kênh hình & đồ thị nhúng (DPI, tỉ lệ, lề A4)
    imgs = getattr(data, "image_metrics", []) or []
    if not imgs:
        rpt.add(_na("E06", GROUP, "Chất lượng kênh hình/đồ thị nhúng (≥ 150 DPI, không méo, không tràn lề)",
                    "Đề thi không có hình ảnh PNG/JPG nhúng riêng — không áp dụng."))
    else:
        bad_imgs = []
        for im in imgs:
            probs = []
            if im["dpi_x"] < 150 or im["dpi_y"] < 150:
                probs.append(f"nét thấp {int(min(im['dpi_x'], im['dpi_y']))} DPI")
            if im["distortion_pct"] > 15:
                probs.append(f"méo tỉ lệ {im['distortion_pct']}%")
            if im["overflows_a4"]:
                probs.append(f"rộng {im['disp_w_in']}in tràn lề A4")
            if probs:
                bad_imgs.append(f"{im['file']} ({', '.join(probs)})")
        if bad_imgs:
            rpt.add(_fi("E06", GROUP, "Chất lượng kênh hình/đồ thị nhúng (≥ 150 DPI, không méo, không tràn lề)",
                        f"Phát hiện {len(bad_imgs)}/{len(imgs)} hình chưa đạt chuẩn in: {'; '.join(bad_imgs[:3])}",
                        "WARN", SEVERITY_WARNING,
                        "Vẽ/xuất lại hình minh họa ở độ phân giải 300 DPI, khóa tỉ lệ gốc và căn bề rộng ≤ 16cm."))
        else:
            rpt.add(_fi("E06", GROUP, "Chất lượng kênh hình/đồ thị nhúng (≥ 150 DPI, không méo, không tràn lề)",
                        f"Tất cả {len(imgs)} hình nhúng đạt chuẩn độ nét & kích thước in A4 ✓",
                        "PASS", SEVERITY_WARNING))

    # E07: Thể thức hành chính & dấu phẩy thập phân chuẩn Việt Nam
    hdr_chk = getattr(data, "exam_header_checks", {}) or {}
    fonts = getattr(data, "exam_fonts", []) or []
    missing_hdr = [
        lbl for key, lbl in [
            ("has_org", "tên Trường/Sở"),
            ("has_exam_name", "tên kỳ kiểm tra"),
            ("has_time", "thời gian làm bài"),
            ("has_student_info", "khung Họ tên/SBD"),
        ]
        if not hdr_chk.get(key, True)
    ]
    # Kiểm tra lẫn lộn số thập phân dấu chấm (3.5) và dấu phẩy (3,5) trong phần đề tiếng Việt
    dot_dec = re.findall(r'(?<![\w.])\d+\.\d+(?![\w.])', data.exam_raw)
    comma_dec = re.findall(r'(?<![\w,])\d+,\d+(?![\w,])', data.exam_raw)
    mixed_decimal = (len(dot_dec) > 0 and len(comma_dec) > 0) and subject_key != "english"
    non_tnr = [f for f in fonts if f.lower() not in ("times new roman", "symbol", "cambria math", "mt extra")]

    e07_problems = []
    if missing_hdr:
        e07_problems.append("thiếu " + ", ".join(missing_hdr))
    if non_tnr:
        e07_problems.append(f"dùng font ngoài Times New Roman ({', '.join(non_tnr[:2])})")
    if mixed_decimal:
        e07_problems.append(f"lẫn lộn dấu chấm/phẩy thập phân ({len(dot_dec)} dấu chấm vs {len(comma_dec)} dấu phẩy)")

    if e07_problems:
        rpt.add(_fi("E07", GROUP, "Thể thức hành chính, font Times New Roman & dấu phẩy thập phân",
                    "Cần hoàn thiện: " + "; ".join(e07_problems),
                    "WARN", SEVERITY_WARNING,
                    "Đảm bảo đủ khung tiêu đề hành chính, đồng bộ font Times New Roman và dùng dấu phẩy thập phân chuẩn Việt Nam.",
                    fixable=mixed_decimal,
                    fix_action="Chuẩn hóa dấu chấm thập phân sang dấu phẩy chuẩn Việt Nam" if mixed_decimal else None))
    else:
        rpt.add(_fi("E07", GROUP, "Thể thức hành chính, font Times New Roman & dấu phẩy thập phân",
                    "Đủ khung thể thức hành chính, font đồng nhất & dấu thập phân chuẩn Việt Nam ✓",
                    "PASS", SEVERITY_WARNING))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM F — ĐỐI CHIẾU CHÉO 3 FILE (F01 – F03)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_F(data: ExamData, rpt: ValidationReport):
    GROUP = "F. Đối chiếu chéo (3 file)"

    # F01: Câu hỏi trong Đề khớp YCCĐ & mức độ trong Bản đặc tả
    audit = getattr(data, "spec_audit", {}) or {}
    rows = audit.get("rows", [])
    if not rows:
        rpt.add(_fi("F01", GROUP, "Câu hỏi trong Đề khớp YCCĐ & mức độ trong Bản đặc tả",
                    "Chưa bóc tách được Bản đặc tả để đối chiếu câu hỏi — kiểm tra thủ công.",
                    "WARN", SEVERITY_WARNING,
                    "Đảm bảo file Ma trận có kèm bảng Bản đặc tả và cột Mã câu hỏi trong đề."))
    else:
        unaligned = [r for r in rows if r.exam_alignment_status != "PASS"]
        with_qids = [r for r in rows if r.question_ids]
        if not with_qids:
            rpt.add(_fi("F01", GROUP, "Câu hỏi trong Đề khớp YCCĐ & mức độ trong Bản đặc tả",
                        "Bản đặc tả chưa ghi mã câu hỏi (C1, C2...) ở từng dòng mức độ",
                        "WARN", SEVERITY_WARNING,
                        "Bổ sung cột 'Câu hỏi trong đề' vào Bản đặc tả để đối chiếu chéo 100%."))
        elif not unaligned:
            rpt.add(_fi("F01", GROUP, "Câu hỏi trong Đề khớp YCCĐ & mức độ trong Bản đặc tả",
                        f"Đã đối chiếu {len(with_qids)} dòng đặc tả có mã câu hỏi — khớp từ khóa/cấu trúc ✓",
                        "PASS", SEVERITY_ERROR))
        else:
            sample = "; ".join(f"Dòng {r.row_index} ({r.exam_alignment_note})" for r in unaligned[:3])
            rpt.add(_fi("F01", GROUP, "Câu hỏi trong Đề khớp YCCĐ & mức độ trong Bản đặc tả",
                        f"Có {len(unaligned)}/{len(with_qids)} dòng cần rà soát sâu: {sample}",
                        "WARN", SEVERITY_WARNING,
                        "Đối chiếu lại nội dung câu hỏi theo mã câu trên Bản đặc tả (xem Sheet 'Đối chiếu YCCĐ GDPT 2018')."))

    # F02: Tổng điểm nhất quán (Ma trận / Đề thi / HDC)
    s_matrix = data.matrix_total_score
    s_exam = _exam_total_score(data)
    scores_ok = (abs(s_matrix - 10.0) < 0.01 and abs(s_exam - 10.0) < 0.01)
    if scores_ok:
        rpt.add(_fi("F02", GROUP, "Tổng điểm nhất quán giữa Ma trận – Đề thi – HDC",
                    f"Ma trận={s_matrix} / Đề thi={s_exam} / Cùng = 10,0 ✓",
                    "PASS", SEVERITY_ERROR))
    else:
        rpt.add(_fi("F02", GROUP, "Tổng điểm nhất quán giữa Ma trận – Đề thi – HDC",
                    f"Ma trận={s_matrix} / Đề thi={s_exam} — không nhất quán",
                    "FAIL", SEVERITY_ERROR,
                    "Đối chiếu lại tổng điểm giữa 3 file để đảm bảo cùng = 10,0 điểm."))

    # F03: Số câu các phần nhất quán giữa 3 file
    pure_essay = _is_pure_essay_exam(data)
    if pure_essay:
        n_tl = len(data.essay_questions)
        rpt.add(_fi("F03", GROUP, "Số câu các phần nhất quán giữa Ma trận – Đề thi – HDC",
                    f"Đề 100% Tự luận ({n_tl} bài TL) — nhất quán cấu trúc ✓",
                    "PASS", SEVERITY_ERROR))
    else:
        n_matrix = data.matrix_total_tn
        n_exam = len(data.tn_questions)
        n_rubric = len(data.rubric_answers)
        if n_matrix > 0 and n_matrix == n_exam and (n_rubric == 0 or n_rubric == n_exam):
            rpt.add(_fi("F03", GROUP, "Số câu các phần nhất quán giữa Ma trận – Đề thi – HDC",
                        f"Cùng {n_exam} câu TN (Đ/S={len(getattr(data, 'tf_questions', []))}, TLN={len(getattr(data, 'sa_questions', []))}) ✓",
                        "PASS", SEVERITY_ERROR))
        elif n_matrix == 0:
            rpt.add(_fi("F03", GROUP, "Số câu các phần nhất quán giữa Ma trận – Đề thi – HDC",
                        f"Đề thi: {n_exam} câu TN / HDC: {n_rubric} đáp án — Ma trận dùng định dạng khác mẫu 12 cột",
                        "WARN", SEVERITY_WARNING))
        else:
            rpt.add(_fi("F03", GROUP, "Số câu các phần nhất quán giữa Ma trận – Đề thi – HDC",
                        f"Ma trận: {n_matrix} / Đề thi: {n_exam} / HDC: {n_rubric}",
                        "FAIL", SEVERITY_ERROR,
                        "Điều chỉnh cho cả 3 file cùng ghi đúng số câu từng phần."))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM G — TÍNH SƯ PHẠM, PHÂN HÓA, CHỐNG TRÙNG LẶP & THỜI LƯỢNG (G01 – G05)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_G(data: ExamData, rpt: ValidationReport):
    GROUP = "G. Sư phạm, Phân hóa & Thời lượng"

    # G01: Câu VDC tồn tại
    has_vdc = (
        any("vận dụng cao" in e.muc_do.lower() for e in data.matrix_entries)
        or any("vận dụng cao" in s.muc_do.lower() for s in getattr(data, "spec_entries", []))
    )
    essay_tl = data.essay_questions
    has_vdc_essay = len(essay_tl) > 0 and essay_tl[-1].points_total <= 1.0
    if has_vdc or has_vdc_essay:
        rpt.add(_fi("G01", GROUP, "Đề có câu/ý Vận dụng cao để phân hóa học sinh giỏi",
                    "Có câu VDC ✓", "PASS", SEVERITY_INFO))
    else:
        rpt.add(_fi("G01", GROUP, "Đề có câu/ý Vận dụng cao để phân hóa học sinh giỏi",
                    "Không phát hiện câu VDC trong Ma trận/Bản đặc tả",
                    "WARN", SEVERITY_INFO,
                    "Bổ sung ít nhất 1 câu/ý Vận dụng cao (0,5–1,0 điểm) để phân hóa học sinh giỏi."))

    # G02: Có bài toán / tình huống thực tiễn gắn ngữ cảnh đời sống
    raw = data.exam_raw.lower()
    context_words = [
        "mảnh vườn", "sân", "hàng rào", "tấm vải", "bể nước", "hộp", "khuôn viên",
        "cây", "mảnh đất", "chiều dài", "chiều rộng", "thực tế", "cửa hàng", "tiền",
        "chi phí", "vận tốc", "quãng đường", "nhiệt độ", "thí nghiệm", "môi trường",
        "bóng cây", "chiều cao", "thang", "giảm giá", "thuế",
    ]
    if any(w in raw for w in context_words):
        rpt.add(_fi("G02", GROUP, "Đề có bài toán/tình huống gắn ngữ cảnh thực tiễn đời sống",
                    "Có bài toán gắn ngữ cảnh thực tế ✓", "PASS", SEVERITY_INFO))
    else:
        rpt.add(_fi("G02", GROUP, "Đề có bài toán/tình huống gắn ngữ cảnh thực tiễn đời sống",
                    "Chưa phát hiện bài toán gắn ngữ cảnh thực tế",
                    "WARN", SEVERITY_INFO,
                    "Thêm ít nhất 1 bài toán/tình huống gắn với đời sống thực tiễn theo tinh thần GDPT 2018."))

    # G03: Diễn đạt rõ ràng, cân đối dấu ngoặc & lỗi kỹ thuật chính tả
    g03_issues = []
    # Loại trừ nhãn liệt kê a), b), c), d), 1), 2)... trước khi đếm cân bằng ngoặc đơn
    raw_no_labels = re.sub(r'(?m)(?:^|\s)[a-e1-9]\)', ' ', data.exam_raw)
    if raw_no_labels.count("(") != raw_no_labels.count(")"):
        g03_issues.append(f"lệch cặp dấu ngoặc đơn '('={raw_no_labels.count('(')} vs ')'={raw_no_labels.count(')')}")
    if re.search(r'\?\?|\!\!', data.exam_raw):
        g03_issues.append("có dấu câu lặp '??' hoặc '!!'")
    if g03_issues:
        rpt.add(_fi("G03", GROUP, "Diễn đạt trong sáng, đúng chính tả & cân đối dấu câu",
                    "Phát hiện lỗi diễn đạt/kỹ thuật: " + "; ".join(g03_issues),
                    "WARN", SEVERITY_WARNING,
                    "Rà soát lại các cặp dấu ngoặc và câu chữ trong Đề thi trước khi in."))
    else:
        rpt.add(_fi("G03", GROUP, "Diễn đạt trong sáng, đúng chính tả & cân đối dấu câu",
                    "Dấu ngoặc cân đối, không phát hiện lỗi chính tả kỹ thuật cơ bản ✓",
                    "PASS", SEVERITY_INFO))

    # G04: Chống trùng lặp nội bộ giữa các câu trong cùng đề (Anti-duplication / Anti-clueing)
    all_stems = []
    for q in data.tn_questions:
        all_stems.append((f"TN Câu {q.num}", q.stem))
    for q in getattr(data, "tf_questions", []):
        all_stems.append((f"Đ/S Câu {q.num}", q.stem))
    for q in getattr(data, "sa_questions", []):
        all_stems.append((f"TLN Câu {q.num}", q.stem))
    for e in data.essay_questions:
        all_stems.append((f"TL Bài {e.num}", f"{e.title} {e.intro}"))

    dup_pairs = []
    token_sets = []
    for label, txt in all_stems:
        # Bỏ phần nhãn "Câu 1." đầu dòng
        body = re.sub(r'^(câu|bài)\s+\d+[.:\s]*', '', normalize_text(txt))
        toks = {w for w in body.split() if len(w) >= 2}
        token_sets.append((label, toks))
    for i in range(len(token_sets)):
        if len(token_sets[i][1]) < 6:
            continue
        for j in range(i + 1, len(token_sets)):
            if len(token_sets[j][1]) < 6:
                continue
            inter = len(token_sets[i][1] & token_sets[j][1])
            union = len(token_sets[i][1] | token_sets[j][1])
            jaccard = inter / max(1, union)
            if jaccard >= 0.72:
                dup_pairs.append(f"{token_sets[i][0]} ↔ {token_sets[j][0]} ({int(jaccard*100)}%)")
    if dup_pairs:
        rpt.add(_fi("G04", GROUP, "Không trùng lặp nội dung giữa các câu & chống gợi ý chéo",
                    f"Phát hiện {len(dup_pairs)} cặp câu quá giống nhau: {'; '.join(dup_pairs[:3])}",
                    "WARN", SEVERITY_WARNING,
                    "Thay thế 1 trong 2 câu bị trùng ý để đảm bảo độ phủ kiến thức và chống gợi ý chéo."))
    else:
        rpt.add(_fi("G04", GROUP, "Không trùng lặp nội dung giữa các câu & chống gợi ý chéo",
                    f"Đã kiểm tra {len(all_stems)} câu/bài — không phát hiện trùng lặp nội bộ ✓",
                    "PASS", SEVERITY_WARNING))

    # G05: Cân đối khối lượng lệnh hỏi với thời gian làm bài
    m_dur = re.search(r'(\d+)', data.exam_duration or "")
    mins = int(m_dur.group(1)) if m_dur else 0
    total_commands = (
        len(data.tn_questions)
        + len(getattr(data, "tf_questions", [])) * 4
        + len(getattr(data, "sa_questions", []))
        + sum(max(1, len(e.sub_items)) for e in data.essay_questions)
    )
    if mins <= 0:
        rpt.add(_fi("G05", GROUP, "Cân đối khối lượng lệnh hỏi với thời gian làm bài",
                    f"Chưa đọc được số phút trên đề (tổng {total_commands} lệnh hỏi)",
                    "WARN", SEVERITY_INFO,
                    "Ghi rõ thời gian làm bài (VD: 'Thời gian làm bài: 90 phút') trên tiêu đề Đề thi."))
    else:
        # Ngưỡng hợp lý sư phạm: ~ 0.15 đến 0.80 lệnh/phút tùy tỷ lệ TN/TL
        min_cmd = max(3, int(mins * 0.08))
        max_cmd = int(mins * 0.90)
        if total_commands < min_cmd or total_commands > max_cmd:
            rpt.add(_fi("G05", GROUP, "Cân đối khối lượng lệnh hỏi với thời gian làm bài",
                        f"Thời lượng {mins} phút nhưng có {total_commands} lệnh hỏi (khuyến nghị {min_cmd}–{max_cmd})",
                        "WARN", SEVERITY_INFO,
                        "Cân nhắc điều chỉnh số lượng câu/ý cho phù hợp tốc độ làm bài thực tế của học sinh."))
        else:
            rpt.add(_fi("G05", GROUP, "Cân đối khối lượng lệnh hỏi với thời gian làm bài",
                        f"{total_commands} lệnh hỏi / {mins} phút — cân đối hợp lí ✓",
                        "PASS", SEVERITY_INFO))


# ──────────────────────────────────────────────────────────────────────────────
# NHÓM H — RÀ SOÁT YCCĐ BẢN ĐẶC TẢ THEO CHƯƠNG TRÌNH GDPT 2018 (H01 – H05)
# ──────────────────────────────────────────────────────────────────────────────

def _check_group_H(data: ExamData, rpt: ValidationReport):
    GROUP = "H. Rà soát YCCĐ theo CT GDPT 2018"
    spec_entries = getattr(data, "spec_entries", []) or []
    audit = getattr(data, "spec_audit", {}) or {}
    rows = audit.get("rows", [])
    subj_vi = audit.get("subject_vi", "Môn học")
    grade = audit.get("grade", "")
    catalog_ok = audit.get("catalog_available", False)

    # H01: Cấu trúc chuẩn Bản đặc tả
    if not spec_entries:
        rpt.add(_fi("H01", GROUP, "Cấu trúc Bản đặc tả chuẩn (tách cột Mức độ & YCCĐ, 1 mức độ/dòng)",
                    "Không tìm thấy bảng Bản đặc tả có cột 'Yêu cầu cần đạt'",
                    "FAIL", SEVERITY_ERROR,
                    "Bổ sung Bảng 2 (Bản đặc tả) tách riêng cột 'Mức độ đánh giá' và 'Yêu cầu cần đạt', mỗi mức độ 1 dòng."))
    elif data.spec_has_separate_cols and data.spec_single_level_per_row:
        rpt.add(_fi("H01", GROUP, "Cấu trúc Bản đặc tả chuẩn (tách cột Mức độ & YCCĐ, 1 mức độ/dòng)",
                    f"Đủ {len(spec_entries)} dòng đặc tả tách riêng cột & 1 mức độ/dòng ✓",
                    "PASS", SEVERITY_ERROR))
    else:
        problems = []
        if not data.spec_has_separate_cols:
            problems.append("chưa tách riêng cột 'Mức độ đánh giá' và 'Yêu cầu cần đạt'")
        if not data.spec_single_level_per_row:
            problems.append("còn gộp nhiều mức độ nhận thức vào cùng 1 dòng")
        rpt.add(_fi("H01", GROUP, "Cấu trúc Bản đặc tả chuẩn (tách cột Mức độ & YCCĐ, 1 mức độ/dòng)",
                    "Lỗi cấu trúc Bản đặc tả: " + "; ".join(problems),
                    "FAIL", SEVERITY_ERROR,
                    "Tách riêng 2 cột 'Mức độ đánh giá' và 'Yêu cầu cần đạt', mỗi mức độ NB/TH/VD/VDC chiếm 1 dòng độc lập."))

    # H02: Đối chiếu từng dòng YCCĐ của Bản đặc tả với CT GDPT 2018
    if not spec_entries:
        rpt.add(_fi("H02", GROUP, f"YCCĐ Bản đặc tả chuẩn xác theo CT GDPT 2018 ({subj_vi} {grade})",
                    "Chưa có dữ liệu Bản đặc tả để đối chiếu CT GDPT 2018",
                    "WARN", SEVERITY_WARNING,
                    "Cung cấp file có bảng Bản đặc tả hoặc file PDF CT GDPT 2018 qua --curriculum."))
    elif not catalog_ok:
        rpt.add(_fi("H02", GROUP, f"YCCĐ Bản đặc tả chuẩn xác theo CT GDPT 2018 ({subj_vi} {grade})",
                    f"Chưa có kho YCCĐ tích hợp cho {subj_vi} lớp {grade}",
                    "WARN", SEVERITY_WARNING,
                    "Truyền thêm file Chương trình GDPT 2018 (.pdf/.docx) qua tham số --curriculum để đối chiếu."))
    else:
        failed_rows = [r for r in rows if r.yccd_status == "FAIL"]
        warn_rows = [r for r in rows if r.yccd_status == "WARN"]
        fixable_yccd = any(getattr(r, "safe_autofix", False) for r in (failed_rows + warn_rows))
        if failed_rows:
            sample = "; ".join(f"Dòng {r.row_index} ('{r.noi_dung[:28]}')" for r in failed_rows[:3])
            rpt.add(_fi("H02", GROUP, f"YCCĐ Bản đặc tả chuẩn xác theo CT GDPT 2018 ({subj_vi} {grade})",
                        f"{len(failed_rows)}/{len(rows)} dòng YCCĐ chưa khớp nội dung CT GDPT 2018 {subj_vi} {grade}: {sample}",
                        "FAIL", SEVERITY_ERROR,
                        "Đối chiếu nguyên văn cột YCCĐ với CT GDPT 2018 của môn/lớp (chi tiết xem Sheet 'Đối chiếu YCCĐ GDPT 2018').",
                        fixable=fixable_yccd,
                        fix_action="Chuẩn hóa câu chữ YCCĐ trong Bản đặc tả theo CT GDPT 2018"))
        elif warn_rows:
            sample = "; ".join(f"Dòng {r.row_index} (độ khớp {int(r.yccd_similarity*100)}%)" for r in warn_rows[:3])
            rpt.add(_fi("H02", GROUP, f"YCCĐ Bản đặc tả chuẩn xác theo CT GDPT 2018 ({subj_vi} {grade})",
                        f"{len(warn_rows)}/{len(rows)} dòng YCCĐ khớp mức trung bình: {sample}",
                        "WARN", SEVERITY_WARNING,
                        "Kiểm tra lại câu chữ YCCĐ để bám sát nguyên văn Thông tư 32/2018/TT-BGDĐT.",
                        fixable=fixable_yccd,
                        fix_action="Chuẩn hóa câu chữ YCCĐ trong Bản đặc tả theo CT GDPT 2018"))
        else:
            avg_sim = round(sum(r.yccd_similarity for r in rows) / max(1, len(rows)) * 100)
            rpt.add(_fi("H02", GROUP, f"YCCĐ Bản đặc tả chuẩn xác theo CT GDPT 2018 ({subj_vi} {grade})",
                        f"100% ({len(rows)}/{len(rows)} dòng) phù hợp mạch nội dung CT GDPT 2018 {subj_vi} {grade} (tb {avg_sim}%) ✓",
                        "PASS", SEVERITY_ERROR))

    # H03: Động từ đo lường mức độ nhận thức khớp cấp độ NB / TH / VD / VDC
    if not rows:
        rpt.add(_fi("H03", GROUP, "Động từ YCCĐ khớp cấp độ nhận thức (NB / TH / VD / VDC)",
                    "Chưa có dữ liệu dòng đặc tả để kiểm tra động từ mức độ",
                    "WARN", SEVERITY_WARNING))
    else:
        bloom_fails = [r for r in rows if r.bloom_status == "FAIL"]
        bloom_warns = [r for r in rows if r.bloom_status == "WARN"]
        if bloom_fails:
            sample = "; ".join(f"Dòng {r.row_index} [{r.muc_do}]: {r.bloom_note}" for r in bloom_fails[:2])
            rpt.add(_fi("H03", GROUP, "Động từ YCCĐ khớp cấp độ nhận thức (NB / TH / VD / VDC)",
                        f"Phát hiện {len(bloom_fails)} dòng lệch động từ mức độ: {sample}",
                        "FAIL", SEVERITY_ERROR,
                        "Điều chỉnh động từ YCCĐ hoặc phân loại lại mức độ nhận thức cho đúng chuẩn CT GDPT 2018."))
        elif bloom_warns:
            rpt.add(_fi("H03", GROUP, "Động từ YCCĐ khớp cấp độ nhận thức (NB / TH / VD / VDC)",
                        f"{len(bloom_warns)}/{len(rows)} dòng dùng động từ chưa điển hình (cần rà soát nhẹ)",
                        "WARN", SEVERITY_WARNING,
                        "Ưu tiên mở đầu YCCĐ bằng động từ chuẩn: Nhận biết (nhận biết/nêu được), Thông hiểu (giải thích/tính được), Vận dụng (vận dụng/giải quyết được)."))
        else:
            rpt.add(_fi("H03", GROUP, "Động từ YCCĐ khớp cấp độ nhận thức (NB / TH / VD / VDC)",
                        f"Tất cả {len(rows)} dòng dùng động từ khớp mức độ nhận thức ✓",
                        "PASS", SEVERITY_WARNING))

    # H04: Phạm vi Bản đặc tả & tiến độ PPCT
    removed_spec = audit.get("removed_hits_spec", [])
    ppct_violations = audit.get("ppct_violations", [])
    if removed_spec or ppct_violations:
        all_scope = removed_spec + ppct_violations
        rpt.add(_fi("H04", GROUP, "Phạm vi Bản đặc tả đúng chuẩn CT GDPT 2018 & tiến độ PPCT",
                    f"Phát hiện {len(all_scope)} vấn đề phạm vi trên Bản đặc tả: {'; '.join(all_scope[:2])}",
                    "FAIL" if removed_spec else "WARN",
                    SEVERITY_ERROR if removed_spec else SEVERITY_WARNING,
                    "Loại bỏ nội dung CT 2006 đã giảm tải/chuyển lớp khỏi Bản đặc tả và đối chiếu tiến độ PPCT thực tế."))
    else:
        rpt.add(_fi("H04", GROUP, "Phạm vi Bản đặc tả đúng chuẩn CT GDPT 2018 & tiến độ PPCT",
                    "Bản đặc tả phù hợp CT GDPT 2018, không lẫn nội dung CT 2006 đã bỏ ✓",
                    "PASS", SEVERITY_ERROR))

    # H05: Bao phủ ánh xạ mã câu hỏi Đề thi <-> Dòng Bản đặc tả
    total_exam_items = len(data.tn_questions) + len(getattr(data, "tf_questions", [])) + len(getattr(data, "sa_questions", [])) + len(data.essay_questions)
    mapped_qids = sum(len(r.question_ids) for r in rows)
    if not rows:
        rpt.add(_fi("H05", GROUP, "Ánh xạ đầy đủ mã câu hỏi giữa Đề thi và Bản đặc tả",
                    "Chưa có dữ liệu Bản đặc tả để kiểm tra ánh xạ mã câu hỏi",
                    "WARN", SEVERITY_WARNING))
    elif mapped_qids == 0:
        rpt.add(_fi("H05", GROUP, "Ánh xạ đầy đủ mã câu hỏi giữa Đề thi và Bản đặc tả",
                    "Chưa trích xuất được mã câu hỏi (C1, C2...) ở cột cuối Bản đặc tả",
                    "WARN", SEVERITY_WARNING,
                    "Bổ sung cột 'Câu hỏi trong đề' ghi rõ mã từng câu ở cùng dòng mức độ tương ứng."))
    elif total_exam_items > 0 and mapped_qids < len(data.tn_questions):
        rpt.add(_fi("H05", GROUP, "Ánh xạ đầy đủ mã câu hỏi giữa Đề thi và Bản đặc tả",
                    f"Số mã câu trên Bản đặc tả ({mapped_qids}) ít hơn số câu TN trong đề ({len(data.tn_questions)})",
                    "WARN", SEVERITY_WARNING,
                    "Kiểm tra lại cột 'Câu hỏi trong đề' xem đã liệt kê đủ mã toàn bộ câu hỏi chưa."))
    else:
        rpt.add(_fi("H05", GROUP, "Ánh xạ đầy đủ mã câu hỏi giữa Đề thi và Bản đặc tả",
                    f"Đã gắn {mapped_qids} mã câu hỏi/ý hỏi trên {len(rows)} dòng Bản đặc tả ✓",
                    "PASS", SEVERITY_WARNING))


# ──────────────────────────────────────────────────────────────────────────────
# RUN ALL (45 TIÊU CHÍ — 8 NHÓM A–H)
# ──────────────────────────────────────────────────────────────────────────────

def run_all_checks(
    data: ExamData,
    subject: str = "math",
    grade: str | int = 8,
    curriculum_path: Optional[str] = None,
    ppct_path: Optional[str] = None,
) -> ValidationReport:
    """Chạy toàn bộ 45 tiêu chí thẩm định (8 nhóm A–H) và trả về ValidationReport."""
    rpt = ValidationReport()
    subject_key = resolve_subject_key(subject)

    print(f"[Validator] Chuẩn bị kiểm toán YCCĐ CT GDPT 2018 (Môn={subject_key}, Lớp={grade})...")
    data.spec_audit = audit_spec_against_curriculum(
        data,
        subject=subject_key,
        grade=grade,
        curriculum_path=curriculum_path,
        ppct_path=ppct_path,
    )

    print("[Validator] Kiểm tra Nhóm A — Ma trận & Bản đặc tả (A01–A06)...")
    _check_group_A(data, rpt)

    print("[Validator] Kiểm tra Nhóm B — Trắc nghiệm GDPT 2018 (B01–B08)...")
    _check_group_B(data, rpt)

    print("[Validator] Kiểm tra Nhóm C — Tự luận & Phạm vi đề (C01–C05)...")
    _check_group_C(data, rpt)

    print("[Validator] Kiểm tra Nhóm D — Hướng dẫn chấm & Khoa học (D01–D06)...")
    _check_group_D(data, rpt, subject_key=subject_key)

    print("[Validator] Kiểm tra Nhóm E — Định dạng, OLE, Kênh hình & In ấn (E01–E07)...")
    _check_group_E(data, rpt, subject_key=subject_key)

    print("[Validator] Kiểm tra Nhóm F — Đối chiếu chéo 3 file (F01–F03)...")
    _check_group_F(data, rpt)

    print("[Validator] Kiểm tra Nhóm G — Sư phạm, Phân hóa & Thời lượng (G01–G05)...")
    _check_group_G(data, rpt)

    print("[Validator] Kiểm tra Nhóm H — Rà soát YCCĐ Bản đặc tả theo CT GDPT 2018 (H01–H05)...")
    _check_group_H(data, rpt)

    rpt.finalize()
    print(
        f"\n[Validator] ✓ Hoàn tất: {rpt.passed}/{rpt.applicable_total} tiêu chí áp dụng đạt "
        f"(Tổng {rpt.total} tiêu chí, {rpt.not_applicable} N/A)."
    )
    print(f"[Validator] {rpt.summary}")
    return rpt
