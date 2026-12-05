# -*- coding: utf-8 -*-
"""
yccd_checker.py
───────────────
Module nạp kho Yêu cầu cần đạt (YCCĐ) theo Chương trình GDPT 2018 (Thông tư 32/2018/TT-BGDĐT),
đối chiếu từng dòng Bản đặc tả với CT GDPT 2018, kiểm tra động từ mức độ nhận thức,
giới hạn phân phối chương trình (PPCT) và độ khớp với câu hỏi trong đề thi.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Optional


YCCD_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "references", "gdpt2018_yccd")
)

SUBJECT_ALIASES = {
    "toan": "math", "toán": "math", "toán học": "math", "math": "math", "mathematics": "math",
    "khtn": "khtn", "khoa học tự nhiên": "khtn", "khoa hoc tu nhien": "khtn",
    "ly": "physics", "lý": "physics", "vật lý": "physics", "vật lí": "physics",
    "vat ly": "physics", "vat li": "physics", "physics": "physics",
    "hoa": "chemistry", "hóa": "chemistry", "hóa học": "chemistry",
    "hoa hoc": "chemistry", "chemistry": "chemistry",
    "sinh": "biology", "sinh học": "biology", "sinh hoc": "biology", "biology": "biology",
    "van": "literature", "văn": "literature", "ngữ văn": "literature",
    "ngu van": "literature", "literature": "literature",
    "anh": "english", "tiếng anh": "english", "tieng anh": "english", "english": "english",
}

SUBJECT_DISPLAY_VI = {
    "math": "Toán",
    "khtn": "Khoa học tự nhiên",
    "physics": "Vật lí",
    "chemistry": "Hóa học",
    "biology": "Sinh học",
    "literature": "Ngữ văn",
    "english": "Tiếng Anh",
}

LEVEL_NORMALIZE = {
    "nhận biết": "NB", "biết": "NB", "nb": "NB", "b": "NB",
    "thông hiểu": "TH", "hiểu": "TH", "th": "TH", "h": "TH",
    "vận dụng": "VD", "vd": "VD",
    "vận dụng cao": "VDC", "vdc": "VDC",
}

# Stopwords tiếng Việt phổ biến để không làm loãng điểm so khớp từ khóa chuyên môn
_STOPWORDS = {
    "và", "của", "các", "những", "một", "hai", "ba", "trong", "với", "cho", "về",
    "theo", "trên", "dưới", "từ", "đến", "bằng", "qua", "khi", "nếu", "thì",
    "được", "là", "có", "không", "hoặc", "hay", "như", "tại", "vào", "ra",
    "bài", "chương", "phần", "câu", "đơn", "giản", "cơ", "bản", "khái", "niệm",
    "thực", "tiễn", "đời", "sống", "hiểu", "biết", "nêu", "trình", "bày",
    "nhận", "vận", "dụng", "giải", "thích", "xác", "định", "tính", "viết",
}


@dataclass
class SpecAuditRow:
    """Kết quả kiểm định từng dòng của Bản đặc tả so với CT GDPT 2018."""
    row_index: int
    chu_de: str
    noi_dung: str
    muc_do: str
    level_code: str
    spec_yccd: str
    question_ids: list = field(default_factory=list)
    matched_topic: str = ""
    matched_yccd: str = ""
    yccd_similarity: float = 0.0
    topic_match_score: float = 0.0
    safe_autofix: bool = False
    yccd_status: str = "PASS"         # PASS / WARN / FAIL
    bloom_status: str = "PASS"        # PASS / WARN / FAIL
    bloom_note: str = ""
    curriculum_scope_status: str = "PASS"
    exam_alignment_status: str = "PASS"
    exam_alignment_note: str = ""
    overall_note: str = ""


def resolve_subject_key(subject: str) -> str:
    """Chuẩn hóa tên môn học về mã tiếng Anh nội bộ."""
    if not subject:
        return "math"
    key = unicodedata.normalize("NFC", subject).strip().lower()
    return SUBJECT_ALIASES.get(key, key)


def get_subject_display(subject: str) -> str:
    """Trả về tên môn tiếng Việt có dấu."""
    sk = resolve_subject_key(subject)
    return SUBJECT_DISPLAY_VI.get(sk, subject or "Toán")


def normalize_level_code(level_text: str) -> str:
    """Chuẩn hóa chuỗi mức độ nhận thức thành NB / TH / VD / VDC."""
    if not level_text:
        return ""
    low = unicodedata.normalize("NFC", level_text).strip().lower()
    for k, v in LEVEL_NORMALIZE.items():
        if low == k or k in low:
            # Ưu tiên VDC trước VD vì 'vận dụng' là chuỗi con của 'vận dụng cao'
            if "vận dụng cao" in low or "vdc" in low:
                return "VDC"
            return v
    return ""


def normalize_text(text: str) -> str:
    """Chuẩn hóa chữ thường, bỏ dấu câu thừa và gom khoảng trắng."""
    if not text:
        return ""
    t = unicodedata.normalize("NFC", text).lower()
    t = re.sub(r"[^\w\sàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ0-9]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _content_tokens(text: str) -> set[str]:
    norm = normalize_text(text)
    return {w for w in norm.split() if len(w) >= 2 and w not in _STOPWORDS}


def _content_bigrams(text: str) -> set[str]:
    words = [w for w in normalize_text(text).split() if len(w) >= 2]
    return {
        f"{words[i]} {words[i+1]}"
        for i in range(len(words) - 1)
        if not (words[i] in _STOPWORDS and words[i + 1] in _STOPWORDS)
    }


def load_bloom_verbs() -> dict:
    """Đọc bảng động từ mức độ nhận thức chuẩn CT GDPT 2018."""
    path = os.path.join(YCCD_DIR, "bloom_verbs_gdpt2018.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f).get("levels", {})
    return {}


def _extract_text_from_curriculum_file(file_path: str) -> list[str]:
    """Đọc các dòng YCCĐ từ file PDF hoặc DOCX Chương trình GDPT 2018 do GV cung cấp."""
    if not file_path or not os.path.exists(file_path):
        return []
    lines: list[str] = []
    ext = os.path.splitext(file_path)[1].lower()
    try:
        if ext == ".docx":
            from docx import Document
            doc = Document(file_path)
            for p in doc.paragraphs:
                if p.text.strip():
                    lines.append(p.text.strip())
            for tbl in doc.tables:
                for row in tbl.rows:
                    for cell in row.cells:
                        for ln in cell.text.splitlines():
                            if ln.strip():
                                lines.append(ln.strip())
        elif ext == ".pdf":
            try:
                import fitz
                pdf = fitz.open(file_path)
                for page in pdf:
                    for ln in page.get_text("text").splitlines():
                        if ln.strip():
                            lines.append(ln.strip())
            except ImportError:
                pass
    except Exception:
        return []
    # Lọc các dòng dài có chứa dấu hiệu YCCĐ hoặc nội dung chương trình
    return [ln for ln in lines if len(ln) >= 18]


def load_yccd_catalog(
    subject: str,
    grade: str | int,
    curriculum_path: Optional[str] = None,
) -> dict:
    """
    Nạp kho YCCĐ cho môn + lớp.
    Nếu có curriculum_path (PDF/DOCX), bổ sung thêm các câu YCCĐ trích xuất được.
    """
    subject_key = resolve_subject_key(subject)
    grade_str = str(re.sub(r"\D", "", str(grade)) or grade)

    catalog = {
        "subject_key": subject_key,
        "subject_vi": get_subject_display(subject_key),
        "grade": grade_str,
        "topics": [],
        "removed_or_shifted": [],
        "custom_lines": [],
        "has_builtin": False,
    }

    json_path = os.path.join(YCCD_DIR, f"{subject_key}.json")
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        grades_map = raw.get("grades", {})
        if grade_str in grades_map:
            catalog["topics"] = grades_map[grade_str]
            catalog["has_builtin"] = True
        for item in raw.get("removed_or_shifted_from_2006", []):
            if str(item.get("grade", "")) == grade_str:
                catalog["removed_or_shifted"].append(item)

    if curriculum_path:
        custom_lines = _extract_text_from_curriculum_file(curriculum_path)
        if custom_lines:
            catalog["custom_lines"] = custom_lines

    return catalog


def load_ppct_topics(ppct_path: Optional[str]) -> list[str]:
    """Trích danh mục tên bài học từ file PPCT (.docx/.pdf) nếu giáo viên cung cấp."""
    if not ppct_path or not os.path.exists(ppct_path):
        return []
    lines = _extract_text_from_curriculum_file(ppct_path)
    seen = set()
    topics = []
    for ln in lines:
        norm = normalize_text(ln)
        if len(norm) >= 6 and norm not in seen:
            seen.add(norm)
            topics.append(ln)
    return topics


def check_bloom_verb_alignment(
    level_code: str,
    yccd_text: str,
    bloom_levels: dict,
) -> tuple[str, str]:
    """
    Kiểm tra động từ đầu câu / trong YCCĐ có khớp với mức độ nhận thức (NB/TH/VD/VDC) không.
    Trả về (status: PASS|WARN|FAIL, note: str).
    """
    if not level_code or not yccd_text:
        return "WARN", "Thiếu thông tin mức độ nhận thức hoặc nội dung YCCĐ."

    norm_yccd = normalize_text(yccd_text)
    if not bloom_levels or level_code not in bloom_levels:
        return "PASS", "Chưa có từ điển động từ cho mức độ này."

    lvl_cfg = bloom_levels[level_code]
    expected_verbs = [normalize_text(v) for v in lvl_cfg.get("verbs", [])]
    forbidden_verbs = [normalize_text(v) for v in lvl_cfg.get("forbidden_primary_verbs", [])]

    # Tách các mệnh đề theo dấu ; hoặc xuống dòng
    clauses = [normalize_text(c) for c in re.split(r"[;\n]+", yccd_text) if normalize_text(c)]
    first_clause = clauses[0] if clauses else norm_yccd

    # Kiểm tra động từ cấm (lệch cấp độ rõ rệt: VD ghi "vận dụng" vào dòng Nhận biết)
    for fv in forbidden_verbs:
        if fv and (first_clause.startswith(fv) or f" {fv} " in f" {first_clause} "):
            return (
                "FAIL",
                f"Mức '{lvl_cfg.get('label', level_code)}' nhưng YCCĐ lại dùng động từ '{fv}' thuộc cấp độ khác.",
            )

    # Kiểm tra có khớp động từ đặc trưng của mức độ đó không
    for ev in expected_verbs:
        if ev and (ev in first_clause or ev in norm_yccd):
            return "PASS", f"Động từ khớp mức {lvl_cfg.get('label', level_code)} ('{ev}')."

    # Nếu NB nhưng chỉ toàn động từ kiểu "phân tích", "chứng minh", "giải quyết"
    if level_code == "NB":
        if any(norm_yccd.startswith(x) for x in ("chứng minh", "vận dụng", "thiết kế", "đề xuất giải pháp")):
            return "FAIL", "Dòng Nhận biết đang chứa YCCĐ bậc Vận dụng."

    return (
        "WARN",
        f"Chưa thấy động từ đo lường chuẩn của mức {lvl_cfg.get('label', level_code)} trong YCCĐ — cần GV rà soát lại.",
    )


def _best_yccd_match(
    spec_topic: str,
    spec_yccd: str,
    level_code: str,
    catalog: dict,
) -> tuple[float, float, str, str]:
    """
    Tìm mục YCCĐ khớp nhất trong kho CT GDPT 2018 (hoặc file --curriculum).
    Trọng số chính nằm ở nội dung cột YCCĐ (tránh trường hợp tên bài khớp nhưng
    nội dung YCCĐ bị viết sai hoàn toàn hoặc sai môn/sai lớp).
    Trả về (score 0..1, topic_match_score 0..1, matched_topic, matched_yccd_text).
    """
    yccd_tokens = _content_tokens(spec_yccd)
    yccd_bigrams = _content_bigrams(spec_yccd)
    topic_tokens = _content_tokens(spec_topic)
    yccd_norm = normalize_text(spec_yccd)
    best_score = 0.0
    best_topic_score = 0.0
    best_topic = ""
    best_yccd = ""

    # Lưu riêng gợi ý tốt nhất theo chủ đề + cùng mức độ (dùng khi YCCĐ viết lệch hoàn toàn)
    fallback_topic_score = 0.0
    fallback_topic = ""
    fallback_yccd = ""

    # 1. Tìm trong kho JSON chuẩn
    for item in catalog.get("topics", []):
        topic_name = item.get("topic", "")
        strand = item.get("strand", "")
        topic_kw_tokens = _content_tokens(
            " ".join(item.get("keywords", [])) + " " + topic_name + " " + strand
        )
        topic_overlap = 0.0
        if topic_tokens and topic_kw_tokens:
            topic_overlap = len(topic_tokens & topic_kw_tokens) / max(1, min(len(topic_tokens), 5))

        levels_dict = item.get("levels", {})
        candidates: list[tuple[str, bool]] = []
        if level_code in levels_dict:
            candidates.extend((c, True) for c in levels_dict[level_code])
        elif level_code == "VDC" and "VD" in levels_dict:
            candidates.extend((c, True) for c in levels_dict["VD"])
        for lv_key, lv_list in levels_dict.items():
            if lv_key != level_code and not (level_code == "VDC" and lv_key == "VD"):
                candidates.extend((c, False) for c in lv_list)

        for cand, same_level in candidates:
            if same_level and topic_overlap > fallback_topic_score:
                fallback_topic_score = topic_overlap
                fallback_topic = f"{strand} → {topic_name}"
                fallback_yccd = cand

            cand_norm = normalize_text(cand)
            cand_tokens = _content_tokens(cand)
            if not yccd_tokens or not cand_tokens:
                continue

            # Độ trùng từ khóa chuyên môn (unigram + bigram) giữa 2 đoạn YCCĐ
            common_tokens = yccd_tokens & cand_tokens
            common_bigrams = yccd_bigrams & _content_bigrams(cand)
            yccd_overlap = len(common_tokens) / max(1, min(len(yccd_tokens), 8))
            seq = SequenceMatcher(None, yccd_norm[:180], cand_norm[:180]).ratio()

            # Bắt buộc phải có ít nhất 1 cụm từ chuyên môn 2 chữ (bigram) chung hoặc độ trùng từ >= 35%
            # để tránh dương tính giả khi hai câu khác môn vô tình trùng 1–2 tiếng đơn ("phân", "số")
            if (len(common_bigrams) == 0 and yccd_overlap < 0.35) or len(common_tokens) < 2:
                score = min(0.15, 0.45 * yccd_overlap + 0.06 * seq)
            else:
                level_bonus = 0.08 if same_level else 0.0
                bigram_bonus = min(0.12, len(common_bigrams) * 0.04)
                score = min(
                    1.0,
                    0.50 * yccd_overlap + 0.18 * seq + 0.14 * topic_overlap + level_bonus + bigram_bonus,
                )

            if score > best_score:
                best_score = score
                best_topic_score = topic_overlap
                best_topic = f"{strand} → {topic_name}"
                best_yccd = cand

    # Nếu nội dung YCCĐ gần như không trùng gì (score <= 0.15) nhưng chủ đề khớp rõ (>= 0.40),
    # ưu tiên hiển thị YCCĐ chuẩn của đúng chủ đề đó làm tham chiếu thay vì chủ đề ngẫu nhiên khác.
    if best_score <= 0.15:
        if fallback_topic_score >= 0.40 and fallback_yccd:
            best_topic_score = fallback_topic_score
            best_topic = fallback_topic
            best_yccd = fallback_yccd
        else:
            best_topic_score = 0.0
            best_topic = ""
            best_yccd = ""

    # 2. Tìm thêm trong các dòng từ file --curriculum nếu có
    for ln in catalog.get("custom_lines", []):
        ln_tokens = _content_tokens(ln)
        if not yccd_tokens or not ln_tokens:
            continue
        overlap = len(yccd_tokens & ln_tokens) / max(1, min(len(yccd_tokens), 8))
        seq = SequenceMatcher(None, yccd_norm[:180], normalize_text(ln)[:180]).ratio()
        score = min(0.15, 0.60 * overlap) if overlap < 0.12 else min(1.0, 0.65 * overlap + 0.35 * seq)
        if score > best_score:
            best_score = score
            best_topic_score = max(best_topic_score, overlap)
            best_topic = "Văn bản CT GDPT 2018 đính kèm"
            best_yccd = ln

    return round(best_score, 3), round(best_topic_score, 3), best_topic, best_yccd


def _build_question_text_map(data) -> dict[str, str]:
    """Tạo bản đồ mã câu hỏi ('C1', '1', 'B1', 'C1a'...) -> nội dung văn bản câu hỏi."""
    q_map: dict[str, str] = {}
    for q in getattr(data, "tn_questions", []):
        txt = f"{q.stem} {' '.join(q.choices)}".strip()
        q_map[f"c{q.num}"] = txt
        q_map[f"câu {q.num}"] = txt
        q_map[str(q.num)] = txt
    for es in getattr(data, "essay_questions", []):
        base = f"{es.title} {es.intro}".strip()
        q_map[f"b{es.num}"] = base
        q_map[f"bài {es.num}"] = base
        q_map[f"c{es.num}"] = base
        for sub in getattr(es, "sub_items", []):
            lbl = sub.label.rstrip("). ").lower()
            full_sub = f"{base} {sub.stem}".strip()
            q_map[f"b{es.num}{lbl}"] = full_sub
            q_map[f"c{es.num}{lbl}"] = full_sub
            q_map[f"{es.num}{lbl}"] = full_sub
    return q_map


def _parse_question_ids(raw_ids: str) -> list[str]:
    """Tách chuỗi mã câu hỏi dạng 'C1, C2, C17a, Bài 1b' thành danh sách chuẩn hóa."""
    if not raw_ids:
        return []
    tokens = re.split(r"[,;\n]+", raw_ids)
    out = []
    for tk in tokens:
        t = tk.strip()
        if t:
            out.append(t)
    return out


def audit_spec_against_curriculum(
    data,
    subject: str = "math",
    grade: str | int = 8,
    curriculum_path: Optional[str] = None,
    ppct_path: Optional[str] = None,
) -> dict:
    """
    Thực hiện kiểm toán toàn diện Bản đặc tả theo CT GDPT 2018.
    Trả về dict chứa:
      - rows: list[SpecAuditRow]
      - catalog_available: bool
      - removed_hits: list[str]
      - unmapped_questions: list[str]
      - ppct_violations: list[str]
    """
    catalog = load_yccd_catalog(subject, grade, curriculum_path)
    bloom_levels = load_bloom_verbs()
    ppct_topics = load_ppct_topics(ppct_path)
    q_map = _build_question_text_map(data)

    spec_entries = getattr(data, "spec_entries", []) or []
    rows: list[SpecAuditRow] = []

    # Phát hiện kiến thức thuộc CT 2006 đã bỏ/chuyển lớp bằng patterns đặc hiệu (tránh dương tính giả)
    def _scan_removed(raw_blob: str) -> list[str]:
        hits = []
        low_blob = unicodedata.normalize("NFC", raw_blob or "").lower()
        for rem in catalog.get("removed_or_shifted", []):
            patterns = rem.get("patterns") or []
            matched = False
            for pat in patterns:
                p_low = unicodedata.normalize("NFC", pat).lower()
                if p_low and p_low in low_blob:
                    matched = True
                    break
            if matched:
                hits.append(f"{rem.get('topic')} ({rem.get('reason')})")
        return hits

    removed_hits_spec = _scan_removed(getattr(data, "matrix_raw", ""))
    removed_hits_exam = _scan_removed(getattr(data, "exam_raw", ""))
    removed_hits = list(dict.fromkeys(removed_hits_spec + removed_hits_exam))

    ppct_violations: list[str] = []
    ppct_norm_blob = " | ".join(normalize_text(x) for x in ppct_topics)

    for idx, sp in enumerate(spec_entries, 1):
        lvl_code = normalize_level_code(sp.muc_do)
        q_ids = _parse_question_ids(sp.ma_cau)

        # 1. Đối chiếu YCCĐ với CT GDPT 2018
        if catalog["has_builtin"] or catalog["custom_lines"]:
            sim, topic_score, matched_topic, matched_yccd = _best_yccd_match(
                sp.noi_dung or sp.chu_de, sp.yccd_text, lvl_code, catalog
            )
            if sim >= 0.42:
                yccd_status = "PASS"
            elif sim >= 0.24:
                yccd_status = "WARN"
            else:
                yccd_status = "FAIL"
        else:
            sim, topic_score, matched_topic, matched_yccd = 0.0, 0.0, "", ""
            yccd_status = "WARN"

        safe_autofix = bool(
            yccd_status in ("FAIL", "WARN")
            and matched_yccd
            and topic_score >= 0.35
        )

        # 2. Kiểm tra động từ đo lường mức độ nhận thức
        bloom_status, bloom_note = check_bloom_verb_alignment(lvl_code, sp.yccd_text, bloom_levels)

        # 3. Kiểm tra phạm vi PPCT nếu người dùng cung cấp file PPCT
        scope_status = "PASS"
        if ppct_topics and sp.noi_dung:
            nd_tokens = _content_tokens(sp.noi_dung)
            if nd_tokens:
                hits = sum(1 for t in nd_tokens if t in ppct_norm_blob)
                if hits / len(nd_tokens) < 0.35:
                    scope_status = "WARN"
                    ppct_violations.append(f"Dòng {idx} ('{sp.noi_dung}') chưa tìm thấy trong PPCT đính kèm.")

        # 4. Kiểm tra câu hỏi trong đề có khớp từ khóa của YCCĐ ở dòng đặc tả này không
        align_status = "PASS"
        align_notes = []
        yccd_tokens = _content_tokens(f"{sp.noi_dung} {sp.yccd_text}")
        for qid in q_ids:
            qkey = normalize_text(qid).replace(".", "")
            # Thử nhiều biến thể khóa
            q_txt = (
                q_map.get(qkey)
                or q_map.get(qkey.replace("câu ", "c"))
                or q_map.get(qkey.replace("bài ", "b"))
                or q_map.get(re.sub(r"^(câu|bài)\s*", "", qkey))
            )
            if q_txt is None:
                continue
            q_tokens = _content_tokens(q_txt)
            # Nếu câu hỏi chủ yếu là công thức MathType OLE ([OLE]), python-docx không đọc hết text toán học
            if "[ole]" in q_txt.lower() and len(q_tokens) < 3:
                align_notes.append(f"{qid}: chứa công thức OLE (cần đối chiếu trực quan)")
                continue
            if yccd_tokens and q_tokens:
                common = yccd_tokens & q_tokens
                if not common:
                    align_status = "WARN"
                    align_notes.append(f"{qid}: ít từ khóa trùng YCCĐ")

        notes = []
        if yccd_status == "FAIL":
            notes.append("YCCĐ chưa khớp nội dung CT GDPT 2018 của môn/lớp này.")
        elif yccd_status == "WARN" and (catalog["has_builtin"] or catalog["custom_lines"]):
            notes.append("YCCĐ khớp mức trung bình, cần đối chiếu câu chữ nguyên văn.")
        if bloom_status != "PASS":
            notes.append(bloom_note)
        if align_notes:
            notes.append("; ".join(align_notes))

        rows.append(
            SpecAuditRow(
                row_index=idx,
                chu_de=sp.chu_de,
                noi_dung=sp.noi_dung,
                muc_do=sp.muc_do,
                level_code=lvl_code,
                spec_yccd=sp.yccd_text,
                question_ids=q_ids,
                matched_topic=matched_topic,
                matched_yccd=matched_yccd,
                yccd_similarity=sim,
                topic_match_score=topic_score,
                safe_autofix=safe_autofix,
                yccd_status=yccd_status,
                bloom_status=bloom_status,
                bloom_note=bloom_note,
                curriculum_scope_status=scope_status,
                exam_alignment_status=align_status,
                exam_alignment_note="; ".join(align_notes) if align_notes else "Khớp từ khóa/cấu trúc",
                overall_note=" | ".join(notes) if notes else "Đạt chuẩn CT GDPT 2018",
            )
        )

    return {
        "rows": rows,
        "catalog_available": catalog["has_builtin"] or bool(catalog["custom_lines"]),
        "subject_vi": catalog["subject_vi"],
        "grade": catalog["grade"],
        "removed_hits": removed_hits,
        "removed_hits_spec": removed_hits_spec,
        "removed_hits_exam": removed_hits_exam,
        "ppct_violations": ppct_violations,
    }


def find_best_official_yccd(
    subject: str,
    grade: str | int,
    spec_topic: str,
    spec_yccd: str,
    level_code: str,
    curriculum_path: Optional[str] = None,
) -> Optional[str]:
    """Tìm câu YCCĐ chuẩn gần nhất trong CT GDPT 2018 để phục vụ auto-fix/gợi ý chuẩn hóa."""
    catalog = load_yccd_catalog(subject, grade, curriculum_path)
    if not (catalog["has_builtin"] or catalog["custom_lines"]):
        return None
    sim, topic_score, _, matched_yccd = _best_yccd_match(spec_topic, spec_yccd, level_code, catalog)
    if (sim >= 0.24 or topic_score >= 0.40) and matched_yccd:
        return matched_yccd
    return None
