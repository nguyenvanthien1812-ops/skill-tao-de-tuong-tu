#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================================
MODULE: interactive_exam_builder.py (v1.0.0 - Mobile-First GDPT 2018 HTML Exam Suite)
HỆ THỐNG TỰ ĐỘNG TẠO ĐỀ THI TƯƠNG TÁC DẠNG HTML CHUẨN GDPT 2018 (TỐI ƯU DI ĐỘNG)

Tính năng cốt lõi:
1. Hỗ trợ 2 Phong cách sư phạm chuẩn mực:
   - Style 1 (exam_online): "Thi & Kiểm tra Online" (giao diện thi trực tuyến:
     HUD đồng hồ đếm ngược, Bottom Bar + Slide-up Drawer Ma trận câu hỏi, Đúng/Sai
     dạng thẻ trên màn hình nhỏ, nút gõ nhanh − , / cho Trả lời ngắn, Auto-save
     localStorage, Custom Modal chống chặn WebView Zalo, đồng bộ Google Sheets phân lớp).
   - Style 2 (interactive_board): "Bài giảng & Ôn tập Tương tác" (chia đôi màn hình:
     Bảng trắng nháp tay cảm ứng, Cây viết chú thích lời giải, Dark Mode, Gợi ý
     từng bậc, Lời giải từng bước, Chế độ GV/HS, đồng bộ Google Sheets phân lớp).
2. Kiến trúc Kép (#static + #appInteractive) chống lỗi iPhone Zalo QuickLook:
   - Tự động chuyển toàn bộ công thức LaTeX ($...$, $$...$$) sang Pure HTML/CSS
     Math (.fr, .sq .rad, .vec, .hat, .cases, sup/sub, ký hiệu Unicode) cho cả
     Bản đọc tĩnh (#static) lẫn Fallback 0ms khi ngoại tuyến (offline).
   - Khi trình xem tắt JS (như Zalo iOS / Apple QuickLook): ẩn hoàn toàn vỏ
     tương tác chết, chỉ hiện Bản đọc sạch đẹp kèm hướng dẫn mở trình duyệt / link web.
   - Khi chạy trên trình duyệt (Safari / Chrome / Link web): tự động bật tương tác
     và nâng cấp công thức bằng KaTeX 0.16 CDN nếu có mạng.
3. Tự động kiểm định chất lượng (Mobile & JS QA Gate) + đóng gói sẵn thư mục
   Netlify Drop (index.html) để gửi link cho học sinh iPhone/Android.
=============================================================================
"""

import argparse
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


# ─── BẢO MẬT BẢN QUYỀN ────────────────────────────────────────────────────────
def _require_license():
    try:
        scripts_dir = os.path.dirname(os.path.abspath(__file__))
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import license_manager
        return license_manager.require_valid_license()
    except ImportError:
        raise PermissionError(
            "LỖI BẢN QUYỀN: Không tìm thấy hệ thống xác minh bản quyền (license_manager.py)."
        )


_require_license()

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = SKILL_DIR / "templates"


# ─── BỘ CHUYỂN ĐỔI LATEX -> PURE HTML/CSS MATH (RECURSIVE DESCENT PARSER) ────
_SYM_MAP = {
    "\\le": "≤", "\\leq": "≤", "\\leqslant": "≤",
    "\\ge": "≥", "\\geq": "≥", "\\geqslant": "≥",
    "\\neq": "≠", "\\ne": "≠", "\\infty": "∞", "\\cdot": "·",
    "\\Rightarrow": "⇒", "\\implies": "⇒",
    "\\Leftrightarrow": "⇔", "\\iff": "⇔",
    "\\to": "→", "\\rightarrow": "→", "\\leftarrow": "←", "\\mapsto": "↦",
    "\\perp": "⊥", "\\parallel": "∥", "\\angle": "∠", "\\triangle": "Δ",
    "\\in": "∈", "\\notin": "∉", "\\subset": "⊂", "\\subseteq": "⊆",
    "\\supset": "⊃", "\\supseteq": "⊇", "\\setminus": "∖",
    "\\emptyset": "∅", "\\varnothing": "∅",
    "\\approx": "≈", "\\equiv": "≡", "\\sim": "∼", "\\simeq": "≃",
    "\\pm": "±", "\\mp": "∓", "\\times": "×", "\\div": "÷",
    "\\cap": "∩", "\\cup": "∪", "\\%": "%", "\\{": "{", "\\}": "}",
    "\\mid": "|", "\\vert": "|", "\\|": "∥",
    "\\forall": "∀", "\\exists": "∃",
    "\\ldots": "…", "\\dots": "…", "\\cdots": "⋯", "\\vdots": "⋮",
    "\\alpha": "α", "\\beta": "β", "\\gamma": "γ", "\\delta": "δ",
    "\\Delta": "Δ", "\\epsilon": "ε", "\\varepsilon": "ε",
    "\\theta": "θ", "\\lambda": "λ", "\\mu": "μ", "\\pi": "π",
    "\\rho": "ρ", "\\sigma": "σ", "\\varphi": "φ", "\\phi": "φ",
    "\\omega": "ω", "\\Omega": "Ω", "\\circ": "°", "\\prime": "′",
    "\\sum": "∑", "\\prod": "∏", "\\int": "∫",
}

_SPACE_MAP = {
    "\\;": " ", "\\,": " ", "\\:": " ", "\\ ": " ",
    "\\quad": "\u2003", "\\qquad": "\u2003\u2003", "\\!": "", "~": " ",
}

_RELS = set("=<>≤≥≈⇒⇔≠∈⊂⊆→⊥∥≡")
_FUNCS = {
    "ln", "log", "lg", "sin", "cos", "tan", "cot", "arcsin", "arccos",
    "arctan", "min", "max", "lim", "exp", "sup", "inf", "deg", "gcd", "lcm",
}
_SKIP_CMDS = {
    "\\left", "\\right", "\\big", "\\Big", "\\bigg", "\\Bigg",
    "\\bigl", "\\bigr", "\\Bigl", "\\Bigr", "\\displaystyle",
    "\\textstyle", "\\scriptstyle", "\\limits", "\\nolimits", "\\hfill",
}
_BB_MAP = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ"}


class _LatexMathParser:
    """Chuyển chuỗi biểu thức toán LaTeX thuần (trong $...$) sang HTML/CSS chuẩn SGK."""

    def __init__(self, src: str):
        self.s = src
        self.i = 0
        self.n = len(src)

    def _skip_ws(self):
        while self.i < self.n and self.s[self.i] in " \t\n\r":
            self.i += 1

    def _read_cmd(self) -> str:
        j = self.i + 1
        if j < self.n and self.s[j].isalpha():
            while j < self.n and self.s[j].isalpha():
                j += 1
        elif j < self.n:
            j += 1
        cmd = self.s[self.i:j]
        self.i = j
        return cmd

    def _raw_group(self) -> str:
        self._skip_ws()
        if self.i >= self.n:
            return ""
        if self.s[self.i] != "{":
            ch = self.s[self.i]
            self.i += 1
            return ch
        depth = 0
        j = self.i
        while j < self.n:
            ch = self.s[j]
            if ch == "\\":
                j += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    res = self.s[self.i + 1:j]
                    self.i = j + 1
                    return res
            j += 1
        res = self.s[self.i + 1:]
        self.i = self.n
        return res

    def _group(self) -> str:
        self._skip_ws()
        if self.i < self.n and self.s[self.i] == "{":
            self.i += 1
            res = self._seq(stop_char="}")
            if self.i < self.n and self.s[self.i] == "}":
                self.i += 1
            return res
        return self._atom()

    def _stacked_func(self, word: str) -> str:
        self._skip_ws()
        while self.s.startswith("\\limits", self.i) or self.s.startswith("\\nolimits", self.i):
            self._read_cmd()
            self._skip_ws()
        if self.i < self.n and self.s[self.i] == "_":
            self.i += 1
            sub = self._group()
            return f'<span class="lim"><span>{word}</span><span class="limsub">{sub}</span></span>'
        return f'<span class="fn">{word}</span>'

    def _atom(self) -> str:
        self._skip_ws()
        if self.i >= self.n:
            return ""
        c = self.s[self.i]
        if c == "\\":
            if self.s.startswith("\\\\", self.i):
                self.i += 2
                return "<br>"
            cmd = self._read_cmd()
            if cmd in _SKIP_CMDS:
                if cmd in ("\\left", "\\right"):
                    self._skip_ws()
                    if self.i < self.n and self.s[self.i] == ".":
                        self.i += 1
                return ""
            if cmd in _SPACE_MAP:
                return _SPACE_MAP[cmd]
            if cmd in ("\\frac", "\\dfrac", "\\tfrac", "\\cfrac"):
                num = self._group()
                den = self._group()
                return f'<span class="fr"><span>{num}</span><span>{den}</span></span>'
            if cmd == "\\sqrt":
                self._skip_ws()
                deg_html = ""
                if self.i < self.n and self.s[self.i] == "[":
                    end_b = self.s.find("]", self.i)
                    if end_b != -1:
                        deg_raw = self.s[self.i + 1:end_b]
                        self.i = end_b + 1
                        deg_html = f"<sup>{_LatexMathParser(deg_raw).parse()}</sup>"
                body = self._group()
                return f'<span class="sq">{deg_html}√<span class="rad">{body}</span></span>'
            if cmd in ("\\overrightarrow", "\\vec"):
                return f'<span class="vec">{self._group()}</span>'
            if cmd in ("\\widehat", "\\hat"):
                return f'<span class="hat">{self._group()}</span>'
            if cmd in ("\\overline", "\\bar"):
                return f'<span class="ovl">{self._group()}</span>'
            if cmd == "\\mathbb":
                raw = self._raw_group().strip()
                return _BB_MAP.get(raw, html_lib.escape(raw))
            if cmd in ("\\mathrm", "\\text", "\\textrm", "\\operatorname", "\\mbox"):
                raw = self._raw_group()
                return f'<span class="rm">{html_lib.escape(raw)}</span>'
            if cmd in ("\\textbf", "\\mathbf"):
                raw = self._raw_group()
                return f"<b>{html_lib.escape(raw)}</b>"
            if cmd in ("\\textit", "\\mathit"):
                raw = self._raw_group()
                return f"<i>{html_lib.escape(raw)}</i>"
            if cmd == "\\begin":
                env = self._raw_group().strip()
                end_tag = f"\\end{{{env}}}"
                end_pos = self.s.find(end_tag, self.i)
                body = self.s[self.i:end_pos] if end_pos != -1 else self.s[self.i:]
                self.i = (end_pos + len(end_tag)) if end_pos != -1 else self.n
                rows = [r.replace("&", " ").strip() for r in body.split("\\\\") if r.strip()]
                if env == "cases":
                    inner = "".join(f"<span>{_LatexMathParser(r).parse()}</span>" for r in rows)
                    return f'<span class="cases"><span class="brace">{{</span><span class="rows">{inner}</span></span>'
                return "<br>".join(_LatexMathParser(r).parse() for r in rows)
            if cmd == "\\end":
                self._raw_group()
                return ""
            word = cmd[1:]
            if word in _FUNCS:
                if word in ("lim", "max", "min", "sup", "inf"):
                    return self._stacked_func(word)
                return f'<span class="fn">{word}</span>'
            if cmd in _SYM_MAP:
                val = _SYM_MAP[cmd]
                return f'<span class="rel">{html_lib.escape(val)}</span>' if val in _RELS else html_lib.escape(val)
            return html_lib.escape(word)

        if c == "{":
            if self.s.startswith("{,}", self.i):
                self.i += 3
                return ","
            self.i += 1
            res = self._seq(stop_char="}")
            if self.i < self.n and self.s[self.i] == "}":
                self.i += 1
            return res

        self.i += 1
        if c.isalpha() and ord(c) < 128:
            return f"<i>{c}</i>"
        if c == "'":
            return "′"
        if c == "-":
            return '<span class="bin">−</span>'
        if c == "+":
            return '<span class="bin">+</span>'
        if c in _RELS:
            return f'<span class="rel">{html_lib.escape(c)}</span>'
        if c == "&":
            return " "
        return html_lib.escape(c)

    def _seq(self, stop_char: str | None = None) -> str:
        out = []
        while self.i < self.n:
            if stop_char is not None and self.s[self.i] == stop_char:
                break
            ch = self.s[self.i]
            if ch in ("^", "_"):
                self.i += 1
                self._skip_ws()
                if ch == "^" and self.s.startswith("\\circ", self.i):
                    self.i += 5
                    out.append("°")
                    continue
                grp = self._group()
                out.append(f"<sup>{grp}</sup>" if ch == "^" else f"<sub>{grp}</sub>")
                continue
            out.append(self._atom())
        return "".join(out)

    def parse(self) -> str:
        h = self._seq(stop_char=None)
        h = re.sub(
            r'(^|[(\[;{,]|<span class="rel">[^<]*</span>)<span class="bin">([−+])</span>',
            r"\1\2",
            h,
        )
        return h


_MATH_SPAN_RE = re.compile(
    r"\$\$([\s\S]*?)\$\$"
    r"|\\\[([\s\S]*?)\\\]"
    r"|(?<!\\)\$([^$\n]+?)(?<!\\)\$"
    r"|\\\(([\s\S]*?)\\\)"
)


def render_rich_math_html(text: str, with_katex_hooks: bool = True) -> str:
    """
    Chuyển chuỗi chứa văn bản HTML + LaTeX ($..$, $$..$$) sang Pure-CSS HTML Math.
    - Bảo toàn 100% thẻ <svg>...</svg> và HTML hợp lệ (<table>, <b>, <br>...).
    - Nếu with_katex_hooks=True: bọc công thức bằng <span class="m mx" data-latex="...">
      để vừa hiển thị tức thì offline ở 0ms, vừa tự nâng cấp sang KaTeX khi có mạng.
    - Nếu with_katex_hooks=False (dùng cho #static): HTML thuần 100% không cần JS.
    """
    if not text:
        return ""

    # Tạm tách <svg>...</svg> để không bao giờ đụng vào SVG markup
    svg_slots = []

    def _stash_svg(m):
        svg_slots.append(m.group(0))
        return f"@@SVG_SLOT_{len(svg_slots) - 1}@@"

    masked = re.sub(r"<svg\b[\s\S]*?</svg>", _stash_svg, str(text), flags=re.IGNORECASE)

    def _repl_math(m):
        if m.group(1) is not None or m.group(2) is not None:
            raw = (m.group(1) if m.group(1) is not None else m.group(2)).strip()
            disp = True
        else:
            raw = (m.group(3) if m.group(3) is not None else m.group(4)).strip()
            disp = False
        rendered = _LatexMathParser(raw).parse()
        if with_katex_hooks:
            esc_raw = html_lib.escape(raw, quote=True)
            if disp:
                return f'<div class="dmath mx" data-disp="1" data-latex="{esc_raw}">{rendered}</div>'
            return f'<span class="m mx" data-disp="0" data-latex="{esc_raw}">{rendered}</span>'
        if disp:
            return f'<div class="dmath">{rendered}</div>'
        return f'<span class="m">{rendered}</span>'

    converted = _MATH_SPAN_RE.sub(_repl_math, masked)
    converted = converted.replace("\\$", "$")

    for idx, svg_code in enumerate(svg_slots):
        converted = converted.replace(f"@@SVG_SLOT_{idx}@@", svg_code)
    return converted


# ─── CHUẨN HÓA SCHEMA DỮ LIỆU ĐỀ THI ──────────────────────────────────────────
def _strip_vietnamese_accents(text: str) -> str:
    s = str(text or "").replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _slugify(text: str) -> str:
    ascii_text = _strip_vietnamese_accents(text or "de_thi")
    s = re.sub(r"[^a-zA-Z0-9]+", "_", ascii_text).strip("_").lower()
    return s[:48] or "de_thi_tuong_tac"


def _normalize_classes(raw_classes) -> list[str]:
    """Chuẩn hóa danh sách lớp học để dựng dropdown chọn lớp chính xác cho Google Sheets phân tab."""
    items = []
    if isinstance(raw_classes, str):
        items = [x.strip() for x in re.split(r"[,;\n|]+", raw_classes) if x.strip()]
    elif isinstance(raw_classes, (list, tuple)):
        items = [str(x).strip() for x in raw_classes if str(x).strip()]
    seen = set()
    out = []
    for c in items:
        key = c.lower()
        if key not in seen:
            seen.add(key)
            out.append(c)
    return out


def normalize_exam_data(raw: dict) -> dict:
    """Chuẩn hóa mọi biến thể JSON đề thi về cấu trúc thống nhất chuẩn GDPT 2018."""
    meta_in = raw.get("meta") or {}
    duration_min = meta_in.get("duration_minutes") or meta_in.get("duration")
    if not duration_min and raw.get("durationSeconds"):
        duration_min = max(1, int(round(raw["durationSeconds"] / 60)))
    duration_min = int(duration_min or 90)

    title = str(meta_in.get("title") or raw.get("title") or "ĐỀ KIỂM TRA TƯƠNG TÁC").strip()
    style = str(meta_in.get("style") or raw.get("style") or "exam_online").strip().lower()
    if style in ("1", "online", "exam", "exam_online"):
        style = "exam_online"
    elif style in ("2", "board", "lecture", "interactive", "interactive_board"):
        style = "interactive_board"
    else:
        style = "exam_online"

    classes = _normalize_classes(
        meta_in.get("classes") if meta_in.get("classes") is not None else raw.get("classes")
    )

    meta = {
        "title": title,
        "brand_short": str(meta_in.get("brand_short") or title).strip(),
        "org": str(meta_in.get("org") or "").strip(),
        "school": str(meta_in.get("school") or "").strip(),
        "subject": str(meta_in.get("subject") or "Môn: TOÁN").strip(),
        "date": str(meta_in.get("date") or f"Chuẩn GDPT 2018 • {duration_min} phút").strip(),
        "code": str(meta_in.get("code") or "Mã đề 001").strip(),
        "author": str(meta_in.get("author") or "").strip(),
        "copyright": str(meta_in.get("copyright") or meta_in.get("copyright_text") or meta_in.get("license_note") or "").strip(),
        "classes": classes,
        "duration_minutes": duration_min,
        "p1_point": float(meta_in.get("p1_point") or 0.25),
        "p3_point": float(meta_in.get("p3_point") or 0.5),
        "google_sheet_url": str(meta_in.get("google_sheet_url") or raw.get("google_sheet_url") or "").strip(),
        "style": style,
        "slug": meta_in.get("slug") or _slugify(title),
    }

    part1 = []
    for idx, q in enumerate(raw.get("part1") or []):
        opts = list(q.get("options") or q.get("opts") or [])
        ans = q.get("answer") if q.get("answer") is not None else q.get("correct")
        if isinstance(ans, str) and ans.strip().upper() in ("A", "B", "C", "D"):
            ans = "ABCD".index(ans.strip().upper())
        part1.append({
            "id": q.get("id") or (idx + 1),
            "stem": q.get("stem") or q.get("question") or q.get("text") or "",
            "fig": q.get("fig") or q.get("svg") or q.get("img") or "",
            "options": opts,
            "answer": int(ans if ans is not None else 0),
            "solution": q.get("solution") or q.get("explanation") or q.get("sol") or "",
            "hints": list(q.get("hints") or []),
        })

    offset2 = len(part1)
    part2 = []
    for idx, q in enumerate(raw.get("part2") or []):
        raw_items = q.get("items") or q.get("subItems") or []
        ans_list = q.get("answers") or []
        norm_items = []
        for s_idx, it in enumerate(raw_items):
            if isinstance(it, str):
                corr = bool(ans_list[s_idx]) if s_idx < len(ans_list) else True
                norm_items.append({
                    "key": "abcd"[s_idx] if s_idx < 4 else str(s_idx + 1),
                    "text": it,
                    "answer": corr,
                    "explanation": "",
                })
            else:
                raw_c = it.get("answer") if it.get("answer") is not None else it.get("correct")
                if raw_c is None:
                    raw_c = it.get("ans")
                if isinstance(raw_c, bool):
                    c_bool = raw_c
                else:
                    c_bool = str(raw_c).strip().upper() in ("D", "Đ", "TRUE", "T", "1", "ĐÚNG", "DUNG")
                norm_items.append({
                    "key": it.get("key") or ("abcd"[s_idx] if s_idx < 4 else str(s_idx + 1)),
                    "text": it.get("text") or it.get("t") or "",
                    "answer": c_bool,
                    "explanation": it.get("explanation") or it.get("exp") or "",
                })

        sol = q.get("solution") or q.get("explanation") or q.get("sol") or ""
        if not sol and any(it["explanation"] for it in norm_items):
            sol = "".join(
                f'<div style="margin-bottom:6px;"><b>Ý {it["key"]}) [Đáp án: {"Đúng" if it["answer"] else "Sai"}]:</b> {it["explanation"]}</div>'
                for it in norm_items if it["explanation"]
            )
        part2.append({
            "id": q.get("id") or (offset2 + idx + 1),
            "stem": q.get("stem") or q.get("context") or q.get("text") or "",
            "fig": q.get("fig") or q.get("svg") or q.get("img") or "",
            "items": norm_items,
            "solution": sol,
            "hints": list(q.get("hints") or []),
        })

    offset3 = offset2 + len(part2)
    part3 = []
    for idx, q in enumerate(raw.get("part3") or []):
        acc = q.get("accepted") or q.get("acc") or []
        if not acc and q.get("answer") is not None:
            acc = [str(q["answer"])]
        if not acc and q.get("ans") is not None:
            acc = [str(q["ans"])]
        part3.append({
            "id": q.get("id") or (offset3 + idx + 1),
            "stem": q.get("stem") or q.get("question") or q.get("text") or "",
            "fig": q.get("fig") or q.get("svg") or q.get("img") or "",
            "accepted": [str(a) for a in acc],
            "solution": q.get("solution") or q.get("explanation") or q.get("sol") or "",
            "hints": list(q.get("hints") or []),
        })

    offset4 = offset3 + len(part3)
    part4 = []
    for idx, q in enumerate(raw.get("part4") or []):
        part4.append({
            "id": q.get("id") or (offset4 + idx + 1),
            "stem": q.get("stem") or q.get("question") or q.get("text") or "",
            "fig": q.get("fig") or q.get("svg") or q.get("img") or "",
            "solution": q.get("solution") or q.get("explanation") or q.get("sol") or "",
            "hints": list(q.get("hints") or []),
        })

    total_q = len(part1) + len(part2) + len(part3) + len(part4)
    return {
        "meta": meta,
        "part1": part1,
        "part2": part2,
        "part3": part3,
        "part4": part4,
        "totalQuestions": total_q,
    }


# ─── RENDER BẢN ĐỌC TĨNH (#static) ────────────────────────────────────────────
def _wrap_fig_html(fig: str) -> str:
    f = str(fig or "").strip()
    if not f:
        return ""
    if f.startswith("<svg") or f.startswith("<img") or f.startswith("<div"):
        return f'<div style="text-align:center; margin:8px 0;">{f}</div>'
    if f.startswith("data:image") or f.endswith((".png", ".jpg", ".jpeg", ".webp")):
        return f'<div style="text-align:center; margin:8px 0;"><img class="fig" src="{html_lib.escape(f, quote=True)}" alt="Hình minh họa"></div>'
    return f'<div style="text-align:center; margin:8px 0;">{f}</div>'


def _build_author_parts(m: dict) -> dict:
    """Tạo các đoạn HTML hiển thị đơn vị & quyền tác giả CHỈ KHI giáo viên có khai báo."""
    org = m.get("org", "").strip()
    school = m.get("school", "").strip()
    author = m.get("author", "").strip()
    copyright_txt = m.get("copyright", "").strip()

    left_lines = []
    if org:
        left_lines.append(f'<div style="font-weight:700;">{html_lib.escape(org)}</div>')
    if school:
        left_lines.append(f'<div style="font-weight:700; text-decoration:underline;">{html_lib.escape(school)}</div>')
    if author:
        left_lines.append(f'<div style="font-size:0.88rem; color:var(--primary-dark); font-weight:600; margin-top:4px;">Biên soạn: {html_lib.escape(author)}</div>')
    elif copyright_txt:
        left_lines.append(f'<div style="font-size:0.86rem; color:var(--primary-dark); font-weight:600; margin-top:4px;">{html_lib.escape(copyright_txt)}</div>')
    left_lines.append(f'<div style="font-size:0.86rem; color:var(--muted); margin-top:4px;">(Đề gồm __TOTAL_QUESTIONS__ câu)</div>')

    top_org_school = " &bull; ".join(html_lib.escape(x) for x in (org, school) if x)
    static_author_line = (
        f'<div style="font-size:0.88rem; color:#1e40af; font-weight:600; margin-top:3px;">'
        f'{"Biên soạn: " + html_lib.escape(author) if author else html_lib.escape(copyright_txt)}'
        f'</div>'
        if (author or copyright_txt) else ""
    )

    credit_bits = []
    if author:
        credit_bits.append(f'Biên soạn: <b>{html_lib.escape(author)}</b>')
    if school:
        credit_bits.append(html_lib.escape(school))
    if copyright_txt:
        credit_bits.append(html_lib.escape(copyright_txt))

    credit_inner = " &bull; ".join(credit_bits)
    author_footer_html = f'<footer class="exam-author-footer">{credit_inner}</footer>' if credit_inner else ""
    style2_credit_html = f'<div id="credit">{credit_inner}</div>' if credit_inner else ""
    author_meta_tag = (
        f'<meta name="author" content="{html_lib.escape(author or copyright_txt, quote=True)}">'
        if (author or copyright_txt) else ""
    )
    style2_subheader = (
        f'{html_lib.escape(m["subject"])} • {html_lib.escape(author or copyright_txt)}'
        if (author or copyright_txt) else html_lib.escape(m["subject"])
    )

    return {
        "style1_left_header": "".join(left_lines),
        "top_org_school": top_org_school,
        "static_author_line": static_author_line,
        "author_footer_html": author_footer_html,
        "style2_credit_html": style2_credit_html,
        "author_meta_tag": author_meta_tag,
        "style2_subheader": style2_subheader,
    }


def _build_style1_class_control_html(classes: list[str]) -> str:
    """Dựng <select> chọn lớp nếu giáo viên có danh sách lớp, ngược lại dựng ô <input>."""
    if classes:
        opts = ['<option value="">-- Chọn lớp của em --</option>']
        for cls in classes:
            esc = html_lib.escape(cls, quote=True)
            opts.append(f'<option value="{esc}">{html_lib.escape(cls)}</option>')
        return f'<select id="studentClass" class="field-control">{"".join(opts)}</select>'
    return '<input type="text" id="studentClass" class="field-control" placeholder="Ví dụ: 9A">'


def build_static_body_html(data: dict) -> str:
    """Dựng toàn bộ đề tĩnh thuần HTML + Pure CSS Math để hoạt động 100% khi JS bị chặn."""
    m = data["meta"]
    ap = _build_author_parts(m)
    org_school_row = (
        f'<div style="font-weight:700; margin-bottom:4px;">{ap["top_org_school"]}</div>'
        if ap["top_org_school"] else ""
    )
    chunks = [
        f'<div class="st-header-card">'
        f'{org_school_row}'
        f'<h2 style="margin:6px 0 4px; font-size:1.12rem;">{html_lib.escape(m["title"])}</h2>'
        f'<div style="color:#475569; font-size:0.92rem;">{html_lib.escape(m["subject"])} &bull; {html_lib.escape(m["date"])}</div>'
        f'{ap["static_author_line"]}'
        f'</div>'
    ]

    if data["part1"]:
        chunks.append('<div class="st-part">PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn</div>')
        for idx, q in enumerate(data["part1"]):
            opts_html = "".join(
                f'<div class="st-opt"><b>{"ABCD"[o_i]}.</b> {render_rich_math_html(opt, False)}</div>'
                for o_i, opt in enumerate(q["options"])
            )
            chunks.append(
                f'<div class="st-q">'
                f'<div><b>Câu {idx + 1}.</b> {render_rich_math_html(q["stem"], False)}</div>'
                f'{_wrap_fig_html(q["fig"])}'
                f'<div class="st-opts">{opts_html}</div>'
                f'</div>'
            )

    if data["part2"]:
        chunks.append('<div class="st-part">PHẦN II. Câu trắc nghiệm Đúng / Sai</div>')
        for idx, q in enumerate(data["part2"]):
            rows_html = "".join(
                f'<div class="st-tf-row"><b>{it["key"]})</b> {render_rich_math_html(it["text"], False)}</div>'
                for it in q["items"]
            )
            chunks.append(
                f'<div class="st-q">'
                f'<div><b>Câu {idx + 1}.</b> {render_rich_math_html(q["stem"], False)}</div>'
                f'{_wrap_fig_html(q["fig"])}'
                f'<div class="st-tf">{rows_html}</div>'
                f'</div>'
            )

    if data["part3"]:
        chunks.append('<div class="st-part">PHẦN III. Câu trắc nghiệm Trả lời ngắn</div>')
        for idx, q in enumerate(data["part3"]):
            chunks.append(
                f'<div class="st-q">'
                f'<div><b>Câu {idx + 1}.</b> {render_rich_math_html(q["stem"], False)}</div>'
                f'{_wrap_fig_html(q["fig"])}'
                f'<div class="st-sa">Đáp số: ………………</div>'
                f'</div>'
            )

    if data["part4"]:
        chunks.append('<div class="st-part">PHẦN IV. Tự luận</div>')
        for idx, q in enumerate(data["part4"]):
            chunks.append(
                f'<div class="st-q">'
                f'<div><b>Câu {idx + 1}.</b> {render_rich_math_html(q["stem"], False)}</div>'
                f'{_wrap_fig_html(q["fig"])}'
                f'</div>'
            )

    return "\n".join(chunks)


# ─── RENDER GIAO DIỆN TƯƠNG TÁC PHONG CÁCH 1 (THI ONLINE) ──────────────────────
def _build_style1_parts(data: dict) -> tuple[str, str]:
    q_chunks = []
    nav_chunks = []

    if data["part1"]:
        p1_pt = data["meta"]["p1_point"]
        q_chunks.append(
            f'<div class="section-header">'
            f'<h2>PHẦN I. Câu trắc nghiệm nhiều phương án lựa chọn</h2>'
            f'<p>Thí sinh trả lời từ câu 1 đến câu {len(data["part1"])}. Mỗi câu hỏi chỉ chọn một phương án ({str(p1_pt).replace(".", ",")} điểm/câu).</p>'
            f'</div>'
        )
        nav_chunks.append(f'<div class="nav-group-title">Phần I ({len(data["part1"])} câu)</div><div class="nav-grid">')
        for idx, q in enumerate(data["part1"]):
            q_id = f"p1-q{idx}"
            fig_html = f'<div class="q-fig">{_wrap_fig_html(q["fig"])}</div>' if q["fig"] else ""
            opts_html = "".join(
                f'<div class="mc-opt" id="opt-{q_id}-{o_i}" data-qidx="{idx}" data-oidx="{o_i}">'
                f'<span class="opt-letter">{"ABCD"[o_i]}</span>'
                f'<span>{render_rich_math_html(opt, True)}</span>'
                f'</div>'
                for o_i, opt in enumerate(q["options"])
            )
            q_chunks.append(
                f'<div class="q-card" id="{q_id}">'
                f'<div class="q-head"><span class="q-num">Câu {idx + 1}</span><span class="q-status" id="st-{q_id}"></span></div>'
                f'<div class="q-body-flex"><div class="q-stem">{render_rich_math_html(q["stem"], True)}</div>{fig_html}</div>'
                f'<div class="mc-grid">{opts_html}</div>'
                f'<button type="button" class="btn btn-sol" id="btn-sol-{q_id}" data-sol-for="{q_id}" style="display:none;">📖 Xem lời giải chi tiết</button>'
                f'<div class="sol-box" id="sol-{q_id}"><div class="sol-title">💡 Lời giải chi tiết:</div>{render_rich_math_html(q["solution"], True)}</div>'
                f'</div>'
            )
            nav_chunks.append(f'<div class="nav-dot" data-nav-for="{q_id}">I.{idx + 1}</div>')
        nav_chunks.append("</div>")

    if data["part2"]:
        q_chunks.append(
            f'<div class="section-header">'
            f'<h2>PHẦN II. Câu trắc nghiệm Đúng / Sai</h2>'
            f'<p>Thí sinh trả lời từ câu 1 đến câu {len(data["part2"])}. Trong mỗi ý a), b), c), d), chọn Đúng hoặc Sai (1 ý: 0,1đ; 2 ý: 0,25đ; 3 ý: 0,5đ; 4 ý: 1,0đ).</p>'
            f'</div>'
        )
        nav_chunks.append(f'<div class="nav-group-title">Phần II ({len(data["part2"])} câu)</div><div class="nav-grid">')
        for idx, q in enumerate(data["part2"]):
            q_id = f"p2-q{idx}"
            fig_html = f'<div class="q-fig">{_wrap_fig_html(q["fig"])}</div>' if q["fig"] else ""
            rows_html = "".join(
                f'<div class="tf-row" id="tfrow-{q_id}-{s_i}">'
                f'<div class="tf-prop">'
                f'<span class="tf-label">{it["key"]})</span> {render_rich_math_html(it["text"], True)}'
                f'<div class="tf-ans-tag" id="tfans-{q_id}-{s_i}"></div>'
                f'</div>'
                f'<div class="tf-btns">'
                f'<button type="button" class="tf-btn" id="tfbtn-{q_id}-{s_i}-T" data-qidx="{idx}" data-sidx="{s_i}" data-val="T">Đúng</button>'
                f'<button type="button" class="tf-btn" id="tfbtn-{q_id}-{s_i}-F" data-qidx="{idx}" data-sidx="{s_i}" data-val="F">Sai</button>'
                f'</div>'
                f'</div>'
                for s_i, it in enumerate(q["items"])
            )
            q_chunks.append(
                f'<div class="q-card" id="{q_id}">'
                f'<div class="q-head"><span class="q-num">Câu {idx + 1} (Phần II)</span><span class="q-status" id="st-{q_id}"></span></div>'
                f'<div class="q-body-flex"><div class="q-stem">{render_rich_math_html(q["stem"], True)}</div>{fig_html}</div>'
                f'<div class="tf-list">{rows_html}</div>'
                f'<button type="button" class="btn btn-sol" id="btn-sol-{q_id}" data-sol-for="{q_id}" style="display:none;">📖 Xem lời giải chi tiết</button>'
                f'<div class="sol-box" id="sol-{q_id}"><div class="sol-title">💡 Lời giải chi tiết:</div>{render_rich_math_html(q["solution"], True)}</div>'
                f'</div>'
            )
            nav_chunks.append(f'<div class="nav-dot" data-nav-for="{q_id}">II.{idx + 1}</div>')
        nav_chunks.append("</div>")

    if data["part3"]:
        p3_pt = data["meta"]["p3_point"]
        q_chunks.append(
            f'<div class="section-header">'
            f'<h2>PHẦN III. Câu trắc nghiệm Trả lời ngắn</h2>'
            f'<p>Thí sinh trả lời từ câu 1 đến câu {len(data["part3"])}. Điền kết quả vào ô trống ({str(p3_pt).replace(".", ",")} điểm/câu).</p>'
            f'</div>'
        )
        nav_chunks.append(f'<div class="nav-group-title">Phần III ({len(data["part3"])} câu)</div><div class="nav-grid">')
        for idx, q in enumerate(data["part3"]):
            q_id = f"p3-q{idx}"
            fig_html = f'<div class="q-fig">{_wrap_fig_html(q["fig"])}</div>' if q["fig"] else ""
            q_chunks.append(
                f'<div class="q-card" id="{q_id}">'
                f'<div class="q-head"><span class="q-num">Câu {idx + 1} (Phần III)</span><span class="q-status" id="st-{q_id}"></span></div>'
                f'<div class="q-body-flex"><div class="q-stem">{render_rich_math_html(q["stem"], True)}</div>{fig_html}</div>'
                f'<div class="sa-box">'
                f'<div class="sa-input-row">'
                f'<label for="sa-{q_id}" style="font-weight:700;">Đáp số:</label>'
                f'<input type="text" inputmode="decimal" class="sa-input" id="sa-{q_id}" data-qidx="{idx}" placeholder="Nhập số...">'
                f'<span class="sa-feedback" id="safb-{q_id}"></span>'
                f'</div>'
                f'<div class="sa-chips" id="sachips-{q_id}">'
                f'<span style="font-size:0.8rem;color:var(--muted);">Gõ nhanh:</span>'
                f'<button type="button" class="sa-chip" data-target="sa-{q_id}" data-char="-">−</button>'
                f'<button type="button" class="sa-chip" data-target="sa-{q_id}" data-char=",">,</button>'
                f'<button type="button" class="sa-chip" data-target="sa-{q_id}" data-char="/">/</button>'
                f'<button type="button" class="sa-chip" data-target="sa-{q_id}" data-char="CLEAR">Xóa</button>'
                f'</div>'
                f'</div>'
                f'<button type="button" class="btn btn-sol" id="btn-sol-{q_id}" data-sol-for="{q_id}" style="display:none;">📖 Xem lời giải chi tiết</button>'
                f'<div class="sol-box" id="sol-{q_id}"><div class="sol-title">💡 Lời giải chi tiết:</div>{render_rich_math_html(q["solution"], True)}</div>'
                f'</div>'
            )
            nav_chunks.append(f'<div class="nav-dot" data-nav-for="{q_id}">III.{idx + 1}</div>')
        nav_chunks.append("</div>")

    if data["part4"]:
        q_chunks.append(
            f'<div class="section-header">'
            f'<h2>PHẦN IV. Tự luận</h2>'
            f'<p>Thí sinh trình bày lời giải vào vở/giấy kiểm tra và đối chiếu đáp án sau khi nộp bài.</p>'
            f'</div>'
        )
        nav_chunks.append(f'<div class="nav-group-title">Phần IV ({len(data["part4"])} câu)</div><div class="nav-grid">')
        for idx, q in enumerate(data["part4"]):
            q_id = f"p4-q{idx}"
            fig_html = f'<div class="q-fig">{_wrap_fig_html(q["fig"])}</div>' if q["fig"] else ""
            q_chunks.append(
                f'<div class="q-card" id="{q_id}">'
                f'<div class="q-head"><span class="q-num">Câu {idx + 1} (Phần IV)</span></div>'
                f'<div class="q-body-flex"><div class="q-stem">{render_rich_math_html(q["stem"], True)}</div>{fig_html}</div>'
                f'<div class="essay-note">✍️ Trình bày lời giải chi tiết ra giấy, sau khi nộp bài sẽ mở được đáp án đối chiếu.</div>'
                f'<button type="button" class="btn btn-sol" id="btn-sol-{q_id}" data-sol-for="{q_id}" style="display:none;">📖 Xem đáp án tham khảo</button>'
                f'<div class="sol-box" id="sol-{q_id}"><div class="sol-title">💡 Lời giải chi tiết:</div>{render_rich_math_html(q["solution"], True)}</div>'
                f'</div>'
            )
            nav_chunks.append(f'<div class="nav-dot" data-nav-for="{q_id}">IV.{idx + 1}</div>')
        nav_chunks.append("</div>")

    return "\n".join(q_chunks), "\n".join(nav_chunks)


def _build_style2_qs_list(data: dict) -> list[dict]:
    qs = []
    for q in data["part1"]:
        ans_idx = q["answer"]
        ans_letter = "ABCD"[ans_idx] if 0 <= ans_idx < 4 else str(ans_idx + 1)
        qs.append({
            "part": "I",
            "text": q["stem"],
            "fig": _wrap_fig_html(q["fig"]) if q["fig"] else "",
            "opts": q["options"],
            "ans": ans_letter,
            "sol": q["solution"],
            "hints": q["hints"],
        })
    for q in data["part2"]:
        qs.append({
            "part": "II",
            "text": q["stem"],
            "fig": _wrap_fig_html(q["fig"]) if q["fig"] else "",
            "items": [{"t": it["text"], "ans": bool(it["answer"])} for it in q["items"]],
            "sol": q["solution"],
            "hints": q["hints"],
        })
    for q in data["part3"]:
        qs.append({
            "part": "III",
            "text": q["stem"],
            "fig": _wrap_fig_html(q["fig"]) if q["fig"] else "",
            "accepted": q["accepted"],
            "ans": q["accepted"][0] if q["accepted"] else "",
            "sol": q["solution"],
            "hints": q["hints"],
        })
    for q in data["part4"]:
        qs.append({
            "part": "IV",
            "text": q["stem"],
            "fig": _wrap_fig_html(q["fig"]) if q["fig"] else "",
            "sol": q["solution"],
            "hints": q["hints"],
        })
    return qs


# ─── BỘ KIỂM ĐỊNH CHẤT LƯỢNG DI ĐỘNG & JS QA GATE ──────────────────────────────
def validate_generated_html(html_text: str) -> list[str]:
    """
    Kiểm tra tự động chất lượng file HTML trước khi bàn giao:
    1. Không sót placeholder chưa thay.
    2. Có thẻ viewport chuẩn mobile & #static fallback kèm câu hỏi không rò LaTeX thô.
    3. Tuyệt đối KHÔNG gọi native window.alert/confirm/prompt.
    4. Kiểm tra cú pháp JavaScript (qua node --check nếu máy có Node.js).
    """
    errors = []

    leftover_ph = re.findall(r"__[A-Z0-9_]{4,}__", html_text)
    if leftover_ph:
        errors.append(f"Còn sót placeholder chưa thay thế: {set(leftover_ph)}")

    if 'name="viewport"' not in html_text:
        errors.append("Thiếu thẻ meta viewport cho điện thoại.")

    static_match = re.search(r'<div id="static">([\s\S]*?)<!--\s*={10,}', html_text)
    if not static_match:
        errors.append("Thiếu khối Bản đọc tĩnh dự phòng (#static).")
    else:
        st_body = static_match.group(1)
        if 'class="st-q"' not in st_body:
            errors.append("Khối #static không chứa câu hỏi nào (.st-q) — sẽ bị trắng trang khi mở trên iPhone Zalo QuickLook!")
        leaks = re.findall(r"\\(?:frac|dfrac|tfrac|sqrt|widehat|overrightarrow|begin)\b", st_body)
        if leaks:
            errors.append(f"Khối #static còn sót lệnh LaTeX chưa chuyển sang HTML/CSS: {leaks[:5]}")

    # Kiểm tra các thẻ <script> nội tuyến
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script>", html_text, flags=re.IGNORECASE)
    for idx, js_code in enumerate(scripts):
        if re.search(r"(?<![.\w])(alert|confirm|prompt)\s*\(", js_code):
            errors.append(f"Script #{idx + 1} còn dùng hàm alert/confirm/prompt gốc dễ bị Zalo WebView chặn.")

    if shutil.which("node"):
        combined_js = "\n;\n".join(scripts)
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write(combined_js)
            tmp_js = tf.name
        try:
            res = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
            if res.returncode != 0:
                errors.append(f"Lỗi cú pháp JavaScript (node --check): {res.stderr.strip()}")
        finally:
            try:
                os.unlink(tmp_js)
            except Exception:
                pass

    return errors


# ─── TỰ ĐỘNG XUẤT BẢN LINK WEB TRỰC TIẾP (VERCEL CLI) ───────────────────────
def deploy_web_folder_to_vercel(web_dir: Path, project_slug: str | None = None) -> dict:
    """
    Xuất bản thư mục Web (chứa index.html) lên Vercel bằng Vercel CLI sẵn có trên máy.
    Trả về link https://...vercel.app để gửi thẳng cho học sinh iPhone & Android mở làm ngay.
    """
    vercel_exe = shutil.which("vercel") or shutil.which("vercel.cmd")
    if not vercel_exe:
        return {"deployed": False, "url": None, "reason": "Máy chưa cài Vercel CLI."}

    who = subprocess.run([vercel_exe, "whoami"], capture_output=True, text=True)
    if who.returncode != 0:
        return {"deployed": False, "url": None, "reason": "Vercel CLI chưa đăng nhập."}

    # Đóng gói tạm vào thư mục tên clean_slug để Vercel lấy URL đẹp và không tạo thư mục rác cạnh workspace
    source_dir = Path(web_dir)
    clean_slug = ""
    if project_slug:
        ascii_slug = _strip_vietnamese_accents(project_slug)
        clean_slug = re.sub(r"[^a-z0-9-]+", "-", ascii_slug.lower().replace("_", "-")).strip("-")[:55]

    with tempfile.TemporaryDirectory(prefix="vercel_exam_") as tmp_root:
        if clean_slug:
            deploy_target = Path(tmp_root) / clean_slug
            shutil.copytree(source_dir, deploy_target, ignore=shutil.ignore_patterns(".vercel"))
        else:
            deploy_target = source_dir

        cmd = [vercel_exe, "deploy", str(deploy_target), "--prod", "--yes"]
        proc = subprocess.run(cmd, capture_output=True, text=True)

    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    if proc.returncode != 0:
        return {"deployed": False, "url": None, "reason": combined.strip()[-400:]}

    urls = re.findall(r"https://[a-zA-Z0-9._-]+\.vercel\.app", combined)
    prod_url = urls[-1] if urls else None
    return {
        "deployed": bool(prod_url),
        "url": prod_url,
        "deploy_dir": str(source_dir.resolve()),
        "project_slug": clean_slug or source_dir.name,
        "account": who.stdout.strip().splitlines()[-1] if who.stdout.strip() else "",
    }


# ─── HÀM ĐÓNG GÓI CHÍNH ────────────────────────────────────────────────────────
def build_interactive_exam(
    exam_data_raw: dict,
    output_html_path: str,
    style: str | None = None,
    netlify_dir: str | None = None,
    auto_deploy: bool = False,
) -> dict:
    """
    Sinh file HTML đề thi tương tác hoàn chỉnh (Phong cách 1 hoặc Phong cách 2),
    tối ưu 100% di động, tự động kiểm định chất lượng và tùy chọn đóng gói/deploy link web.
    """
    data = normalize_exam_data(exam_data_raw)
    if style:
        s_norm = str(style).strip().lower()
        if s_norm in ("1", "online", "exam", "exam_online"):
            data["meta"]["style"] = "exam_online"
        elif s_norm in ("2", "board", "lecture", "interactive", "interactive_board"):
            data["meta"]["style"] = "interactive_board"

    chosen_style = data["meta"]["style"]
    tpl_name = (
        "de_bai_giang_tuong_tac_template.html"
        if chosen_style == "interactive_board"
        else "de_thi_online_template.html"
    )
    tpl_path = TEMPLATES_DIR / tpl_name
    if not tpl_path.exists():
        raise FileNotFoundError(f"Không tìm thấy template chuẩn tại: {tpl_path}")

    tpl_html = tpl_path.read_text(encoding="utf-8")
    m = data["meta"]
    ap = _build_author_parts(m)
    static_html = build_static_body_html(data)
    if ap["author_footer_html"]:
        static_html += ap["author_footer_html"]

    # Tránh chuỗi '</script>' bên trong JSON phá thẻ <script>
    config_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    replacements = {
        "__PAGE_TITLE__": html_lib.escape(m["title"]),
        "__BRAND_SHORT__": html_lib.escape(m["brand_short"]),
        "__BADGE_CODE__": html_lib.escape(m["code"]),
        "__HEADER_ORG__": html_lib.escape(m["org"]),
        "__HEADER_SCHOOL__": html_lib.escape(m["school"]),
        "__STYLE1_LEFT_HEADER_HTML__": ap["style1_left_header"].replace("__TOTAL_QUESTIONS__", str(data["totalQuestions"])),
        "__STYLE1_CLASS_CONTROL_HTML__": _build_style1_class_control_html(m["classes"]),
        "__HEADER_TITLE__": html_lib.escape(m["title"]),
        "__HEADER_SUBJECT__": html_lib.escape(m["subject"]),
        "__HEADER_DATE__": html_lib.escape(m["date"]),
        "__AUTHOR_NAME__": html_lib.escape(m["author"]),
        "__AUTHOR_META_TAG__": ap["author_meta_tag"],
        "__AUTHOR_FOOTER_HTML__": ap["author_footer_html"],
        "__STYLE2_SUBHEADER__": ap["style2_subheader"],
        "__STYLE2_CREDIT_HTML__": ap["style2_credit_html"],
        "__DURATION_MINUTES__": str(m["duration_minutes"]),
        "__TOTAL_QUESTIONS__": str(data["totalQuestions"]),
        "__STATIC_BODY_HTML__": static_html,
        "__EXAM_CONFIG_JSON__": config_json,
    }

    if chosen_style == "exam_online":
        q_html, nav_html = _build_style1_parts(data)
        replacements["__INTERACTIVE_QUESTIONS_HTML__"] = q_html
        replacements["__INTERACTIVE_NAV_HTML__"] = nav_html
    else:
        ib_qs = _build_style2_qs_list(data)
        replacements["__IB_QS_JSON__"] = json.dumps(ib_qs, ensure_ascii=False).replace("</", "<\\/")

    out_html = tpl_html
    for k, v in replacements.items():
        out_html = out_html.replace(k, v)

    qa_errors = validate_generated_html(out_html)
    if qa_errors:
        raise ValueError("Kiểm định Mobile/JS thất bại:\n- " + "\n- ".join(qa_errors))

    out_path = Path(output_html_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(out_html, encoding="utf-8")

    web_index_path = None
    effective_web_dir = Path(netlify_dir) if netlify_dir else (
        out_path.parent / re.sub(r"[^a-z0-9-]+", "-", m["slug"].replace("_", "-")).strip("-")
        if auto_deploy else None
    )
    if effective_web_dir:
        effective_web_dir.mkdir(parents=True, exist_ok=True)
        web_index_path = effective_web_dir / "index.html"
        web_index_path.write_text(out_html, encoding="utf-8")

    deploy_info = None
    if auto_deploy and effective_web_dir:
        deploy_info = deploy_web_folder_to_vercel(effective_web_dir, project_slug=m["slug"])

    return {
        "status": "OK",
        "style": chosen_style,
        "total_questions": data["totalQuestions"],
        "output_html": str(out_path.resolve()),
        "netlify_dir": str(effective_web_dir.resolve()) if effective_web_dir else None,
        "netlify_index": str(web_index_path.resolve()) if web_index_path else None,
        "deployed_url": deploy_info.get("url") if deploy_info else None,
        "deploy_info": deploy_info,
        "size_bytes": len(out_html.encode("utf-8")),
    }


def main():
    parser = argparse.ArgumentParser(description="Build mobile-ready GDPT 2018 Interactive HTML Exam")
    parser.add_argument("--input", required=True, help="Đường dẫn file JSON dữ liệu đề thi")
    parser.add_argument("--out", required=True, help="Đường dẫn file .html đầu ra")
    parser.add_argument("--style", default=None, help="1 (exam_online) hoặc 2 (interactive_board)")
    parser.add_argument("--netlify-dir", default=None, help="Thư mục Web chứa index.html để kéo thả lên Netlify/Vercel")
    parser.add_argument("--deploy", action="store_true", help="Tự động xuất bản lên Vercel lấy link https://... nếu máy đã đăng nhập Vercel CLI")
    args = parser.parse_args()

    raw = json.loads(Path(args.input).read_text(encoding="utf-8"))
    res = build_interactive_exam(
        raw,
        args.out,
        style=args.style,
        netlify_dir=args.netlify_dir,
        auto_deploy=args.deploy,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
