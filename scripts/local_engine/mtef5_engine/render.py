r"""
render.py -- Render cong thuc LaTeX thanh anh xem truoc PIL va do chinh xac
kich thuoc/baseline de chen vao Word duoi dang WMF.

Muc tieu:
  - Full size 13 pt giong file Times New Roman13.eqp.
  - Uu tien Times New Roman; tren Linux tu dong dung Tinos/Liberation Serif.
  - Khong ep \frac thanh \dfrac, tranh cong thuc inline qua cao.
  - Lay truc tiep bitmap + depth tu MathTextParser('agg'), khong qua figure
    bbox/padding nen baseline on dinh hon.

render_formula(latex) -> (PIL.Image RGB, width_pt, height_pt, depth_pt)
  depth_pt la phan anh nam duoi baseline, da tinh ca padding duoi.
"""
from __future__ import annotations

import io
import os
import re
from functools import lru_cache
from latex_normalize import normalize_latex_common, normalize_sqrt_groups

FULL_PT = float(os.getenv("MATHTYPE_FULL_PT", "13"))
_DPI = max(96, int(os.getenv("MATHTYPE_RENDER_DPI", "300")))
_PAD_PX = max(0, int(os.getenv("MATHTYPE_RENDER_PAD_PX", "1")))


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return float(default)


_CASES_ROW_GAP_EM = _env_float("MATHTYPE_CASES_ROW_GAP_EM", 0.20)
_CASES_COL_GAP_EM = _env_float("MATHTYPE_CASES_COL_GAP_EM", 0.40)
_CASES_SIDE_GAP_EM = _env_float("MATHTYPE_CASES_SIDE_GAP_EM", 0.075)
_CASES_BRACE_WIDTH_RATIO = _env_float("MATHTYPE_CASES_BRACE_WIDTH_RATIO", 0.155)
_CASES_BRACE_STROKE_RATIO = _env_float("MATHTYPE_CASES_BRACE_STROKE_RATIO", 0.0090)
_CASES_BRACE_OVERHANG_EM = _env_float("MATHTYPE_CASES_BRACE_OVERHANG_EM", 0.045)

# MathText khong ho tro tot tfrac/cfrac; parser MTEF hien cung quy ca bon dang
# ve cung mot template phan so, vi vay preview quy ve \frac la sat nhat.
_FRAC_RE = re.compile(r"\\(?:dfrac|tfrac|cfrac)\b")
_OPERATOR_STAR_RE = re.compile(r"\\operatorname\*\s*\{")
_ENV_RE = re.compile(
    r"\\begin\{(?P<env>cases|aligned|alignedat|align\*?|gather\*?|split|array|matrix|smallmatrix|pmatrix|bmatrix|vmatrix|Vmatrix|Bmatrix)\}"
    r"(?P<body>[\s\S]*?)"
    r"\\end\{(?P=env)\}",
)

# Cac dang ma MathJax cho preview dep hon ro ret. Cong thuc thuong se dung
# MathText de toc do nhanh hon.
_MATHJAX_COMPLEX_RE = re.compile(
    r"(?:"
    r"\\begin\{(?:cases|aligned|alignedat|align\*?|gather\*?|split|array|matrix|smallmatrix|pmatrix|bmatrix|vmatrix|Vmatrix|Bmatrix)\}"
    r"|\\(?:int|iint|iiint|oint)\b"
    r"|\\(?:overbrace|underbrace|overset|underset|substack|xrightarrow|xleftarrow|boxed)\b"
    r")",
)

_VIET_RE = re.compile(r"[\u00C0-\u024F\u1E00-\u1EFF]")
_SIZE_DELIM_RE = re.compile(
    r"\\(?:big|Big|bigg|Bigg|bigl|Bigl|biggl|Biggl|bigr|Bigr|biggr|Biggr|bigm|Bigm|biggm|Biggm)(?![A-Za-z])\s*"
)


def _replace_cmd_1arg(s: str, cmd: str, template: str) -> str:
    """Thay the \\cmd{arg} (ho tro ngoac long nhau) theo template chua '{0}'."""
    needle = "\\" + cmd
    out = []
    i = 0
    n = len(s)
    while i < n:
        if s.startswith(needle, i) and (i + len(needle) >= n or not s[i + len(needle)].isalpha()):
            j = i + len(needle)
            while j < n and s[j].isspace():
                j += 1
            if j < n and s[j] == "{":
                depth = 1
                k = j + 1
                while k < n and depth > 0:
                    if s[k] == "{":
                        depth += 1
                    elif s[k] == "}":
                        depth -= 1
                    k += 1
                arg = s[j + 1:k - 1]
                out.append(template.format(arg))
                i = k
                continue
        out.append(s[i])
        i += 1
    return "".join(out)


def _replace_xarrow(s: str) -> str:
    """Chuyen \\xrightarrow / \\xleftarrow / \\xleftrightarrow / \\xrightleftharpoons -> \\overset/\\underset cho MathText."""
    arrow_map = {
        "xrightarrow": r"\longrightarrow",
        "xleftarrow": r"\longleftarrow",
        "xleftrightarrow": r"\longleftrightarrow",
        "xrightleftharpoons": r"\rightleftharpoons",
        "xleftrightharpoons": r"\leftrightharpoons",
    }
    for cmd, base_arr in arrow_map.items():
        needle = "\\" + cmd
        out = []
        i = 0
        n = len(s)
        while i < n:
            if s.startswith(needle, i) and (i + len(needle) >= n or not s[i + len(needle)].isalpha()):
                j = i + len(needle)
                while j < n and s[j].isspace():
                    j += 1
                bot = None
                if j < n and s[j] == "[":
                    depth = 1
                    k = j + 1
                    while k < n and depth > 0:
                        if s[k] == "[": depth += 1
                        elif s[k] == "]": depth -= 1
                        k += 1
                    bot = s[j + 1:k - 1]
                    j = k
                    while j < n and s[j].isspace():
                        j += 1
                if j < n and s[j] == "{":
                    depth = 1
                    k = j + 1
                    while k < n and depth > 0:
                        if s[k] == "{": depth += 1
                        elif s[k] == "}": depth -= 1
                        k += 1
                    top = s[j + 1:k - 1]
                    has_top = bool(top.strip())
                    has_bot = bool(bot and bot.strip())
                    if has_top and has_bot:
                        out.append(r"\overset{" + top + r"}{\underset{" + bot + "}{" + base_arr + "}}")
                    elif has_top:
                        out.append(r"\overset{" + top + "}{" + base_arr + "}")
                    elif has_bot:
                        out.append(r"\underset{" + bot + "}{" + base_arr + "}")
                    else:
                        out.append(base_arr)
                    i = k
                    continue
            out.append(s[i])
            i += 1
        s = "".join(out)
    return s


def _replace_color(s: str) -> str:
    """Bo \\color{name}{body} -> body de MathText khong bi vo chu tho."""
    needle = r"\color"
    out = []
    i = 0
    n = len(s)
    while i < n:
        if s.startswith(needle, i) and (i + len(needle) >= n or not s[i + len(needle)].isalpha()):
            j = i + len(needle)
            while j < n and s[j].isspace():
                j += 1
            if j < n and s[j] == "{":
                depth = 1
                k = j + 1
                while k < n and depth > 0:
                    if s[k] == "{": depth += 1
                    elif s[k] == "}": depth -= 1
                    k += 1
                j = k
                while j < n and s[j].isspace():
                    j += 1
                if j < n and s[j] == "{":
                    depth = 1
                    k = j + 1
                    while k < n and depth > 0:
                        if s[k] == "{": depth += 1
                        elif s[k] == "}": depth -= 1
                        k += 1
                    out.append(s[j + 1:k - 1])
                    i = k
                    continue
                i = j
                continue
        out.append(s[i])
        i += 1
    return "".join(out)


def _replace_prescript(s: str) -> str:
    """Chuyen \\prescript{sup}{sub}{base} -> {}_{sub}^{sup}{base} cho MathText."""
    needle = r"\prescript"
    out = []
    i = 0
    n = len(s)
    while i < n:
        if s.startswith(needle, i) and (i + len(needle) >= n or not s[i + len(needle)].isalpha()):
            j = i + len(needle)
            args = []
            ok = True
            for _ in range(3):
                while j < n and s[j].isspace(): j += 1
                if j >= n or s[j] != "{":
                    ok = False
                    break
                depth = 1
                k = j + 1
                while k < n and depth > 0:
                    if s[k] == "{": depth += 1
                    elif s[k] == "}": depth -= 1
                    k += 1
                args.append(s[j + 1:k - 1])
                j = k
            if ok and len(args) == 3:
                out.append("{}_{" + args[1] + "}^{" + args[0] + "}" + args[2])
                i = j
                continue
        out.append(s[i])
        i += 1
    return "".join(out)


def _needs_mathjax(latex: str) -> bool:
    """Chi dua cau truc phuc tap sang MathJax trong che do hybrid."""
    return bool(_MATHJAX_COMPLEX_RE.search(latex or ""))


def _normalize(latex: str) -> str:
    """Chuan hoa de MathText render chinh xac, khop 100% voi MTEF v5."""
    s = normalize_latex_common((latex or "").strip())
    s = _FRAC_RE.sub(r"\\frac", s)
    # Matplotlib MathText bao loi voi \& nhung chap nhan & truc tiep; \$ -> ky tu USD
    s = s.replace(r"\&", "&")
    s = s.replace(r"\$", "\uFF04")
    s = s.replace(r"\displaystyle", "").replace(r"\textstyle", "")
    s = s.replace(r"\scriptstyle", "").replace(r"\scriptscriptstyle", "")
    s = _OPERATOR_STAR_RE.sub(r"\\operatorname{", s)

    # Alias LaTeX ma Matplotlib MathText khong ho tro truc tiep
    s = re.sub(r"\\ge(?![A-Za-z])", r"\\geq", s)
    s = re.sub(r"\\le(?![A-Za-z])", r"\\leq", s)
    s = re.sub(r"\\ne(?![A-Za-z])", r"\\neq", s)
    s = re.sub(r"\\implies(?![A-Za-z])", r"\\Rightarrow", s)
    s = re.sub(r"\\iff(?![A-Za-z])", r"\\Leftrightarrow", s)
    s = re.sub(r"\\land(?![A-Za-z])", r"\\wedge", s)
    s = re.sub(r"\\lor(?![A-Za-z])", r"\\vee", s)
    s = re.sub(r"\\not\s*=", r"\\neq", s)
    s = re.sub(r"\\not\s*\\in(?![A-Za-z])", r"\\notin", s)
    s = re.sub(r"\\not\s*\\subset(?![A-Za-z])", "\u2284", s)
    s = re.sub(r"\\nexists(?![A-Za-z])", "\u2204", s)
    s = re.sub(r"\\Re(?![A-Za-z])", "\u211c", s)
    s = re.sub(r"\\Im(?![A-Za-z])", "\u2111", s)
    s = re.sub(r"\\aleph(?![A-Za-z])", "\u2135", s)
    s = re.sub(r"\\wp(?![A-Za-z])", "\u2118", s)
    s = re.sub(r"\\(?:square|Box)(?![A-Za-z])", "\u25a1", s)
    s = re.sub(r"\\blacksquare(?![A-Za-z])", "\u25a0", s)
    s = re.sub(r"\\(?:diamond|Diamond)(?![A-Za-z])", "\u25ca", s)
    s = re.sub(r"\\stackrel(?![A-Za-z])", r"\\overset", s)

    # Ngoac & kich thuoc ngoac
    s = s.replace(r"\lvert", "|").replace(r"\rvert", "|")
    s = s.replace(r"\lVert", r"\|").replace(r"\rVert", r"\|")
    s = _SIZE_DELIM_RE.sub("", s)

    # Cung tron, mui ten duoi, ngoac vuong tren/duoi, gach chan, rut gon, khung, mau, prescript, mod, choose
    for cmd in ("overparen", "wideparen", "overarc"):
        s = _replace_cmd_1arg(s, cmd, r"\overset{{\frown}}{{{0}}}")
    s = _replace_cmd_1arg(s, "underrightarrow", r"\underset{{\rightarrow}}{{{0}}}")
    s = _replace_cmd_1arg(s, "overbracket", r"\overline{{{0}}}")
    s = _replace_cmd_1arg(s, "underbracket", r"\underset{{\text{{—}}}}{{{0}}}")
    s = _replace_cmd_1arg(s, "overbrace", r"\overset{{\frown}}{{{0}}}")
    s = _replace_cmd_1arg(s, "underbrace", r"\underset{{\smile}}{{{0}}}")
    s = _replace_cmd_1arg(s, "underline", r"\underset{{\text{{—}}}}{{{0}}}")
    s = _replace_cmd_1arg(s, "pmod", r"\ (\mathrm{{mod}}\ {0})")
    s = re.sub(r"\\bmod(?![A-Za-z])", r"\\ \\mathrm{mod}\\ ", s)
    s = _replace_cmd_1arg(s, "cancel", r"{0}")
    s = _replace_cmd_1arg(s, "bcancel", r"{0}")
    s = _replace_cmd_1arg(s, "xcancel", r"{0}")
    s = _replace_cmd_1arg(s, "boxed", r"{0}")
    s = _replace_xarrow(s)
    s = _replace_color(s)
    s = _replace_prescript(s)
    # {n \choose k} -> \binom{n}{k}
    s = re.sub(r"\{\s*([^{}]+?)\s*\\choose\s*([^{}]+?)\s*\}", r"\\binom{\1}{\2}", s)

    # Giu khoang trang hop ly trong MathText (khong xoa khoang trang trong \text{...})
    for cmd in (r"\!", r"\,", r"\;", r"\:", r"\quad", r"\qquad"):
        s = s.replace(cmd, r"\ " if cmd in (r"\quad", r"\qquad") else " ")
    # Bo khoang trang LaTeX "\ " o dau/cuoi manh token de khong de lai dau "\" le truoc "$"
    s = re.sub(r"(?:^|\s)\\\s+$", "", s)
    s = re.sub(r"^\s*\\\s+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if s.endswith("\\") and not s.endswith("\\\\"):
        s = s[:-1].rstrip()
    return s


@lru_cache(maxsize=1)
def _font_family() -> str:
    """Chon font preview.

    Mac dinh `mathtype` dung bo STIX native, hinh dang gan preview MathType hon
    tren Linux. Che do `tnr` uu tien Times New Roman that, roi moi fallback Tinos.
    Co the nap font co ban quyen tu thu muc rieng bang MATHTYPE_FONT_DIR.
    """
    from pathlib import Path
    from matplotlib.font_manager import FontProperties, findfont, fontManager

    font_dir = os.getenv("MATHTYPE_FONT_DIR", "").strip()
    if font_dir:
        root = Path(font_dir)
        if root.is_dir():
            for pattern in ("*.ttf", "*.otf", "*.ttc"):
                for fp in root.glob(pattern):
                    try:
                        fontManager.addfont(str(fp))
                    except Exception:
                        pass

    requested = os.getenv("MATHTYPE_PREVIEW_FONT", "").strip()
    style = os.getenv("MATHTYPE_PREVIEW_STYLE", "mathtype").strip().lower()

    if requested:
        candidates = [requested]
    elif style in ("tnr", "times", "times-new-roman"):
        candidates = ["Times New Roman", "Tinos", "Liberation Serif", "STIXGeneral"]
    else:
        # Day la kieu ma ban dau nguoi dung danh gia dep hon.
        candidates = ["STIXGeneral", "Times New Roman", "Tinos", "Liberation Serif"]

    for name in candidates:
        try:
            findfont(FontProperties(family=name), fallback_to_default=False)
            return name
        except Exception:
            continue
    return "STIXGeneral"


def _preview_style() -> str:
    return os.getenv("MATHTYPE_PREVIEW_STYLE", "mathtype").strip().lower()


def _configure_matplotlib(needs_unicode_text: bool = False):
    import matplotlib

    matplotlib.use("Agg")
    family = _font_family()
    style = _preview_style()

    # Neu cong thuc co tieng Viet co dau trong \text{...}, STIXGeneral khong co du glyph
    # Latin Extended Additional (U+1EA0..U+1EF9) -> chuyen sang Times New Roman / DejaVu Serif
    # lam mathtext.rm va dung STIX lam fallback cho ky hieu toan.
    if needs_unicode_text:
        from matplotlib.font_manager import FontProperties, findfont
        vn_family = "DejaVu Serif"
        for cand in ("Times New Roman", "DejaVu Serif", "Liberation Serif", "Tinos"):
            try:
                findfont(FontProperties(family=cand), fallback_to_default=False)
                vn_family = cand
                break
            except Exception:
                continue
        matplotlib.rcParams["font.family"] = vn_family
        matplotlib.rcParams["mathtext.fontset"] = "custom"
        matplotlib.rcParams["mathtext.rm"] = vn_family
        matplotlib.rcParams["mathtext.it"] = f"{vn_family}:italic"
        matplotlib.rcParams["mathtext.bf"] = f"{vn_family}:bold"
        matplotlib.rcParams["mathtext.cal"] = "STIXGeneral"
        matplotlib.rcParams["mathtext.sf"] = "DejaVu Sans"
        matplotlib.rcParams["mathtext.tt"] = "DejaVu Sans Mono"
        matplotlib.rcParams["mathtext.fallback"] = "stix"
        return matplotlib, vn_family

    # STIX native co spacing, integral, radical va italic gan MathType hon.
    if style not in ("tnr", "times", "times-new-roman") and family == "STIXGeneral":
        matplotlib.rcParams["font.family"] = "STIXGeneral"
        matplotlib.rcParams["mathtext.fontset"] = "stix"
    else:
        # Khi server co Times New Roman that, dung no cho Latin/so va STIX cho glyph thieu.
        matplotlib.rcParams["font.family"] = family
        matplotlib.rcParams["mathtext.fontset"] = "custom"
        matplotlib.rcParams["mathtext.rm"] = family
        matplotlib.rcParams["mathtext.it"] = f"{family}:italic"
        matplotlib.rcParams["mathtext.bf"] = f"{family}:bold"
        matplotlib.rcParams["mathtext.cal"] = "STIXGeneral"
        matplotlib.rcParams["mathtext.sf"] = "DejaVu Sans"
        matplotlib.rcParams["mathtext.tt"] = "DejaVu Sans Mono"
        matplotlib.rcParams["mathtext.fallback"] = "stix"
    return matplotlib, family


def _read_braced_arg(s: str, i: int):
    """Doc 1 nhom { ... } tai vi tri i (bo qua space). Tra ve (content, end_idx) hoac (None, i)."""
    n = len(s)
    j = i
    while j < n and s[j].isspace():
        j += 1
    if j >= n or s[j] != "{":
        return None, i
    depth = 1
    k = j + 1
    while k < n and depth > 0:
        if s[k] == "\\":
            k += 2
            continue
        if s[k] == "{":
            depth += 1
        elif s[k] == "}":
            depth -= 1
        k += 1
    return s[j + 1:k - 1], k


def _read_script_arg(s: str, i: int, marker: str):
    """Doc ^arg hoac _arg neu co tai vi tri i. Tra ve (arg_str, new_idx) hoac (None, i)."""
    n = len(s)
    j = i
    while j < n and s[j].isspace():
        j += 1
    if j >= n or s[j] != marker:
        return None, i
    j += 1
    while j < n and s[j].isspace():
        j += 1
    if j >= n:
        return None, i
    if s[j] == "{":
        return _read_braced_arg(s, j)
    if s[j] == "\\":
        k = j + 1
        while k < n and s[k].isalpha():
            k += 1
        return s[j:k], k
    return s[j], j + 1


def _draw_h_arrow(width_px: int, direction: str, em_px: int):
    """Ve mui ten vector ngang 4x supersampled phu tron chieu rong width_px (giong MathType 7)."""
    from PIL import Image, ImageDraw

    scale = 4
    out_w = max(14, int(width_px))
    out_h = max(8, round(em_px * 0.23))
    W = out_w * scale
    H = out_h * scale
    stroke = max(3, round(em_px * 0.044 * scale))
    cy = H * 0.50
    head_len = min(W * 0.36, max(12.0, em_px * 0.22 * scale))
    head_half_h = H * 0.44

    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)

    x_left = stroke * 0.6
    x_right = W - 1 - stroke * 0.6
    shaft_l = x_left + (head_len * 0.65 if direction in ("left", "both") else 0.0)
    shaft_r = x_right - (head_len * 0.65 if direction in ("right", "both") else 0.0)
    if shaft_r > shaft_l:
        draw.line([(shaft_l, cy), (shaft_r, cy)], fill=0, width=stroke)

    if direction in ("right", "both"):
        tip = (x_right, cy)
        top = (x_right - head_len, cy - head_half_h)
        bot = (x_right - head_len, cy + head_half_h)
        notch = (x_right - head_len * 0.68, cy)
        draw.polygon([tip, top, notch, bot], fill=0)

    if direction in ("left", "both"):
        tip = (x_left, cy)
        top = (x_left + head_len, cy - head_half_h)
        bot = (x_left + head_len, cy + head_half_h)
        notch = (x_left + head_len * 0.68, cy)
        draw.polygon([tip, top, notch, bot], fill=0)

    return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)


def _draw_h_arc(width_px: int, em_px: int):
    """Ve cung tron (tmARC) 4x supersampled cong mem phu tron 100% chieu rong width_px."""
    from PIL import Image, ImageDraw

    scale = 4
    out_w = max(16, int(width_px))
    out_h = max(8, round(em_px * 0.22))
    W = out_w * scale
    H = out_h * scale
    stroke = max(3, round(em_px * 0.052 * scale))

    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)

    pad = stroke * 0.8
    p0 = (pad, H - stroke * 0.9)
    p1 = (W * 0.5, -H * 0.42)
    p2 = (W - pad, H - stroke * 0.9)
    pts = []
    n_steps = 64
    for i in range(n_steps + 1):
        t = i / n_steps
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    draw.line(pts, fill=0, width=stroke, joint="curve")
    return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)


def _draw_h_brace(width_px: int, is_over: bool, em_px: int):
    """Ve ngoac nhon ngang (overbrace/underbrace) 4x supersampled phu tron width_px."""
    from PIL import Image, ImageDraw

    scale = 4
    out_w = max(24, int(width_px))
    out_h = max(10, round(em_px * 0.30))
    W = out_w * scale
    H = out_h * scale
    stroke = max(3, round(em_px * 0.044 * scale))

    def fy(y_norm: float) -> float:
        # y_norm=0 la dinh nhon (apex), y_norm=1 la hai dau mut
        y = y_norm * (H - 1 - stroke) + stroke * 0.5
        return y if is_over else (H - 1 - y)

    def cubic(p0, p1, p2, p3, n=32):
        pts = []
        for i in range(n + 1):
            t = i / n
            mt = 1.0 - t
            x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
            y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
            pts.append((x, y))
        return pts

    w = float(W - 1)
    # 4 doan Bezier doi xung trai-phai: muot, co dinh nhon giua va 2 moc o 2 dau
    pad_x = stroke * 0.5
    w_eff = w - 2 * pad_x
    def fx(xn: float) -> float:
        return pad_x + xn * w_eff

    segs = [
        ((fx(0.00), fy(0.95)), (fx(0.02), fy(0.50)), (fx(0.10), fy(0.46)), (fx(0.24), fy(0.46))),
        ((fx(0.24), fy(0.46)), (fx(0.40), fy(0.46)), (fx(0.46), fy(0.40)), (fx(0.50), fy(0.05))),
        ((fx(0.50), fy(0.05)), (fx(0.54), fy(0.40)), (fx(0.60), fy(0.46)), (fx(0.76), fy(0.46))),
        ((fx(0.76), fy(0.46)), (fx(0.90), fy(0.46)), (fx(0.98), fy(0.50)), (fx(1.00), fy(0.95))),
    ]
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    pts = []
    for idx, seg in enumerate(segs):
        cpts = cubic(*seg, n=36)
        if idx:
            cpts = cpts[1:]
        pts.extend(cpts)
    draw.line(pts, fill=0, width=stroke, joint="curve")
    return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)


def _draw_h_bracket(width_px: int, is_over: bool, em_px: int):
    """Ve ngoac vuong ngang (overbracket ⎴ / underbracket ⎵) 4x supersampled."""
    from PIL import Image, ImageDraw

    scale = 4
    out_w = max(18, int(width_px))
    out_h = max(8, round(em_px * 0.22))
    W = out_w * scale
    H = out_h * scale
    stroke = max(3, round(em_px * 0.044 * scale))

    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    x0 = stroke // 2
    x1 = W - 1 - stroke // 2
    if is_over:
        y_bar = stroke // 2
        draw.line([(x0, H - 1), (x0, y_bar), (x1, y_bar), (x1, H - 1)], fill=0, width=stroke, joint="miter")
    else:
        y_bar = H - 1 - stroke // 2
        draw.line([(x0, 0), (x0, y_bar), (x1, y_bar), (x1, 0)], fill=0, width=stroke, joint="miter")
    return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)


_STRETCHY_DECO_RE = re.compile(
    r"\\(?:overrightarrow|overleftarrow|overleftrightarrow|underrightarrow|vec|"
    r"overparen|wideparen|overarc|overbrace|underbrace|overbracket|underbracket)\b"
    r"|\\(?:overset|stackrel)\s*\{\s*\\frown\s*\}"
)
_RICH_TRIG_RE = re.compile(
    r"\\(?:frac|dfrac|tfrac|cfrac)\b"
    r"|(?:\||\\lvert|\\lVert).*?\\(?:frac|dfrac|tfrac|cfrac|sum|int)\b"
)
_FRAC_OR_DECO_RE = re.compile(
    r"\\(?:overrightarrow|overleftarrow|overleftrightarrow|underrightarrow|vec|"
    r"overparen|wideparen|overarc|overbrace|underbrace|overbracket|underbracket|"
    r"frac|dfrac|tfrac|cfrac)\b"
    r"|\\(?:overset|stackrel)\s*\{\s*\\frown\s*\}"
)
_MATH_AXIS_EM = 0.255  # Truc giua cua dau '=', '+', gach phan so tren baseline (chuan STIX/Times)


def _active_full_pt(full_pt=None) -> float:
    if full_pt is not None:
        return max(6.0, min(72.0, float(full_pt)))
    try:
        return max(6.0, min(72.0, float(os.getenv("MATHTYPE_FULL_PT", str(FULL_PT)))))
    except (TypeError, ValueError):
        return FULL_PT


def _read_delim_after(s: str, i: int):
    """Doc ky tu dau ngoac ngay sau \\left hoac \\right. Tra ve (char_or_None, end_idx)."""
    n = len(s)
    j = i
    while j < n and s[j].isspace():
        j += 1
    if j >= n:
        return None, j
    if s[j] == "\\":
        k = j + 1
        if k < n and s[k].isalpha():
            m = k
            while m < n and s[m].isalpha():
                m += 1
            cmd = s[k:m]
            d = {
                "lbrace": "{", "rbrace": "}", "lvert": "|", "rvert": "|", "vert": "|",
                "Vert": "||", "lVert": "||", "rVert": "||",
                "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉",
                "langle": "⟨", "rangle": "⟩",
            }.get(cmd)
            return d, m
        elif k < n:
            ch = s[k]
            d = {"{": "{", "}": "}", "|": "||"}.get(ch, ch)
            return d, k + 1
    ch = s[j]
    return (None if ch == "." else ch), j + 1


def _find_matching_right(s: str, i: int):
    """Tim \\right tuong ung voi \\left bat dau sau vi tri i. Tra ve (right_pos, right_delim, after_idx)."""
    depth = 1
    pos = i
    n = len(s)
    while pos < n:
        if s[pos] == "\\":
            j = pos + 1
            if j < n and s[j].isalpha():
                k = j
                while k < n and s[k].isalpha():
                    k += 1
                cmd = s[j:k]
                if cmd == "left":
                    depth += 1
                    _, pos = _read_delim_after(s, k)
                    continue
                elif cmd == "right":
                    depth -= 1
                    rd, after = _read_delim_after(s, k)
                    if depth == 0:
                        return pos, rd, after
                    pos = after
                    continue
                pos = k
                continue
            pos += 2
            continue
        pos += 1
    return -1, None, i


def _find_matching_bare_bar(s: str, start: int, is_double: bool):
    """Tim dau dong | (hoac \\| / \\rvert / \\rVert) tuong ung voi dau mo bat dau tu start.
    Ho tro long nhau (vd |a - |b||) va ngoac ben trong (vd |[\\vec{a},\\vec{b}]|).
    Tra ve (close_pos, after_idx) hoac (-1, start)."""
    n = len(s)
    pos = start
    brace_d = 0
    group_d = 0
    nested = 0
    _OP_ENDS = ("+", "-", "=", ",", ";", "<", ">", "(", "[", "{", ":")

    def _looks_like_opener(idx: int) -> bool:
        prev = s[start:idx].rstrip()
        if not prev:
            return True
        if prev[-1] in _OP_ENDS:
            return True
        for op in (r"\cdot", r"\times", r"\div", r"\pm", r"\mp", r"\le", r"\ge",
                   r"\leq", r"\geq", r"\ne", r"\neq", r"\in", r"\cup", r"\cap",
                   r"\implies", r"\iff", r"\Rightarrow", r"\Leftrightarrow"):
            if prev.endswith(op):
                return True
        return False

    while pos < n:
        c = s[pos]
        if c == "\\":
            if not is_double and s.startswith(r"\lvert", pos) and (pos + 6 >= n or not s[pos + 6].isalpha()):
                if brace_d == 0 and group_d == 0:
                    nested += 1
                pos += 6
                continue
            if not is_double and s.startswith(r"\rvert", pos) and (pos + 6 >= n or not s[pos + 6].isalpha()):
                if brace_d == 0 and group_d == 0:
                    if nested == 0:
                        return pos, pos + 6
                    nested -= 1
                pos += 6
                continue
            if is_double and s.startswith(r"\lVert", pos) and (pos + 6 >= n or not s[pos + 6].isalpha()):
                if brace_d == 0 and group_d == 0:
                    nested += 1
                pos += 6
                continue
            if is_double and s.startswith(r"\rVert", pos) and (pos + 6 >= n or not s[pos + 6].isalpha()):
                if brace_d == 0 and group_d == 0:
                    if nested == 0:
                        return pos, pos + 6
                    nested -= 1
                pos += 6
                continue
            if is_double and pos + 1 < n and s[pos + 1] == "|":
                if brace_d == 0 and group_d == 0:
                    if _looks_like_opener(pos):
                        nested += 1
                    elif nested == 0:
                        return pos, pos + 2
                    else:
                        nested -= 1
                pos += 2
                continue
            # Bo qua \left...\right nhu 1 khoi can bang
            if s.startswith(r"\left", pos) and (pos + 5 >= n or not s[pos + 5].isalpha()):
                _, is2 = _read_delim_after(s, pos + 5)
                rp, _, af = _find_matching_right(s, is2)
                if rp >= 0:
                    pos = af
                    continue
            j = pos + 1
            if j < n and s[j].isalpha():
                while j < n and s[j].isalpha():
                    j += 1
                pos = j
            else:
                pos += 2
            continue
        if c == "{":
            brace_d += 1
        elif c == "}" and brace_d > 0:
            brace_d -= 1
        elif brace_d == 0 and c in "([":
            group_d += 1
        elif brace_d == 0 and c in ")]" and group_d > 0:
            group_d -= 1
        elif not is_double and brace_d == 0 and group_d == 0 and c == "|":
            if _looks_like_opener(pos):
                nested += 1
            elif nested == 0:
                return pos, pos + 1
            else:
                nested -= 1
        pos += 1
    return -1, start


def _consume_trailing_scripts(s: str, i: int):
    """Doc cap chi so duoi _... va/hoac so mu ^... dinh lien ngay sau 1 token trang tri.
    Tra ve (sub_str_or_None, sup_str_or_None, new_i)."""
    sub_s = None
    sup_s = None
    pos = i
    n = len(s)
    for _ in range(2):
        j = pos
        while j < n and s[j].isspace():
            j += 1
        if j < n and s[j] == "^" and sup_s is None:
            val, nxt = _read_script_arg(s, pos, "^")
            if val is not None:
                sup_s = val
                pos = nxt
                continue
        if j < n and s[j] == "_" and sub_s is None:
            val, nxt = _read_script_arg(s, pos, "_")
            if val is not None:
                sub_s = val
                pos = nxt
                continue
        break
    return sub_s, sup_s, pos


def _tokenize_top_level_stretchy(raw: str):
    """Tach chuoi LaTeX thanh danh sach token ('text', s) va cac token trang tri co gian,
    co xu ly de quy \\left...\\right, |...|, \\|...\\|, \\frac, \\sqrt va chi so _/^ dinh kem."""
    tokens = []
    buf = []
    i = 0
    n = len(raw)
    depth = 0

    def flush():
        if buf:
            txt = "".join(buf)
            if txt.strip():
                tokens.append(("text", txt))
            buf.clear()

    def emit_deco(tok, next_i: int, attach_scripts: bool = True) -> int:
        if attach_scripts:
            sub_s, sup_s, after_sc = _consume_trailing_scripts(raw, next_i)
            if sub_s is not None or sup_s is not None:
                tokens.append(("scripted", tok, (sub_s, sup_s)))
                return after_sc
        tokens.append(tok)
        return next_i

    while i < n:
        c = raw[i]
        if c == "{":
            depth += 1
            buf.append(c)
            i += 1
            continue
        if c == "}":
            if depth > 0:
                depth -= 1
            buf.append(c)
            i += 1
            continue
        # Tri tuyet doi tran |...| chua vector/cung/ngoac/phan so ben trong
        if depth == 0 and c == "|":
            cpos, after = _find_matching_bare_bar(raw, i + 1, is_double=False)
            if cpos > i + 1:
                inner = raw[i + 1:cpos]
                if _STRETCHY_DECO_RE.search(inner) or re.search(r"\\(?:frac|dfrac|tfrac|cfrac|sum|int)\b", inner):
                    flush()
                    i = emit_deco(("lr_fence", inner, ("|", "|")), after)
                    continue
        if depth == 0 and c == "\\":
            # \| ... \| (chuan vector tran)
            if i + 1 < n and raw[i + 1] == "|":
                cpos, after = _find_matching_bare_bar(raw, i + 2, is_double=True)
                if cpos > i + 2:
                    inner = raw[i + 2:cpos]
                    if _STRETCHY_DECO_RE.search(inner) or re.search(r"\\(?:frac|dfrac|tfrac|cfrac|sum|int)\b", inner):
                        flush()
                        i = emit_deco(("lr_fence", inner, ("||", "||")), after)
                        continue
            j = i + 1
            if j < n and raw[j].isalpha():
                k = j
                while k < n and raw[k].isalpha():
                    k += 1
                cmd = raw[j:k]
                if cmd in ("lvert", "lVert"):
                    is_dbl = (cmd == "lVert")
                    cpos, after = _find_matching_bare_bar(raw, k, is_double=is_dbl)
                    if cpos > k:
                        inner = raw[k:cpos]
                        if _STRETCHY_DECO_RE.search(inner) or re.search(r"\\(?:frac|dfrac|tfrac|cfrac|sum|int)\b", inner):
                            flush()
                            dch = "||" if is_dbl else "|"
                            i = emit_deco(("lr_fence", inner, (dch, dch)), after)
                            continue
                if cmd == "left":
                    ld, inner_start = _read_delim_after(raw, k)
                    rpos, rd, after = _find_matching_right(raw, inner_start)
                    if rpos >= 0:
                        inner = raw[inner_start:rpos]
                        if _FRAC_OR_DECO_RE.search(inner):
                            flush()
                            i = emit_deco(("lr_fence", inner, (ld, rd)), after)
                            continue
                        # Khong chua trang tri co gian / phan so -> giu nguyen trong buf
                        buf.append(raw[i:after])
                        i = after
                        continue
                elif cmd in ("frac", "dfrac", "tfrac", "cfrac"):
                    num, end1 = _read_braced_arg(raw, k)
                    if num is not None:
                        den, end2 = _read_braced_arg(raw, end1)
                        if den is not None:
                            # Dong bo 100% co chu moi phan so cap ngoai qua frac_rich (1.00*pt khop MathType Full)
                            flush()
                            i = emit_deco(("frac_rich", num, den), end2)
                            continue
                elif cmd == "sqrt":
                    pos_s = k
                    while pos_s < n and raw[pos_s].isspace():
                        pos_s += 1
                    idx_arg = None
                    if pos_s < n and raw[pos_s] == "[":
                        d_sq = 1
                        p_sq = pos_s + 1
                        while p_sq < n and d_sq > 0:
                            if raw[p_sq] == "[": d_sq += 1
                            elif raw[p_sq] == "]": d_sq -= 1
                            p_sq += 1
                        idx_arg = raw[pos_s + 1:p_sq - 1]
                        pos_s = p_sq
                    rad, end_r = _read_braced_arg(raw, pos_s)
                    if rad is not None:
                        if _FRAC_OR_DECO_RE.search(rad) or (idx_arg and _FRAC_OR_DECO_RE.search(idx_arg)):
                            flush()
                            i = emit_deco(("sqrt_rich", rad, idx_arg), end_r)
                            continue
                        buf.append(raw[i:end_r])
                        i = end_r
                        continue
                elif cmd in ("overline", "underline"):
                    arg, end_i = _read_braced_arg(raw, k)
                    if arg is not None:
                        if _FRAC_OR_DECO_RE.search(arg):
                            flush()
                            i = emit_deco((f"{cmd}_rich", arg, None), end_i, attach_scripts=True)
                            continue
                        buf.append(raw[i:end_i])
                        i = end_i
                        continue
                elif cmd in (
                    "overrightarrow", "overleftarrow", "overleftrightarrow", "underrightarrow", "vec",
                    "overparen", "wideparen", "overarc",
                    "overbrace", "underbrace", "overbracket", "underbracket",
                ):
                    arg, end_i = _read_braced_arg(raw, k)
                    if arg is not None:
                        flush()
                        if cmd in ("overbrace", "overbracket"):
                            lbl, end_i = _read_script_arg(raw, end_i, "^")
                            i = emit_deco((cmd, arg, lbl), end_i, attach_scripts=False)
                        elif cmd in ("underbrace", "underbracket"):
                            lbl, end_i = _read_script_arg(raw, end_i, "_")
                            i = emit_deco((cmd, arg, lbl), end_i, attach_scripts=False)
                        else:
                            i = emit_deco((cmd, arg, None), end_i, attach_scripts=True)
                        continue
                elif cmd in ("overset", "stackrel"):
                    top_arg, end1 = _read_braced_arg(raw, k)
                    if top_arg is not None and top_arg.strip() == r"\frown":
                        base_arg, end2 = _read_braced_arg(raw, end1)
                        if base_arg is not None:
                            flush()
                            i = emit_deco(("overparen", base_arg, None), end2, attach_scripts=True)
                            continue
        buf.append(c)
        i += 1
    flush()
    return tokens


def _render_plain_mathtext(latex: str, pt_size: float = None):
    """Render 1 doan LaTeX don bang Matplotlib MathText, tra ve (PIL.Image RGB, depth_px) khong pad."""
    import numpy as np
    from matplotlib.font_manager import FontProperties
    from matplotlib.mathtext import MathTextParser
    from PIL import Image, ImageDraw, ImageOps

    raw = (latex or "").strip()
    if not raw:
        return Image.new("RGB", (1, 1), "white"), 0.0
    is_boxed = bool(re.fullmatch(r"\\boxed\s*\{[\s\S]+\}", raw))
    is_cancel = bool(re.fullmatch(r"\\cancel\s*\{[\s\S]+\}", raw))
    is_underline = bool(re.fullmatch(r"\\underline\s*\{[\s\S]+\}", raw))
    norm = _normalize(raw)
    if is_underline:
        norm = _normalize(re.sub(r"^\\underline\s*\{([\s\S]+)\}$", r"\1", raw))
    has_vn = bool(_VIET_RE.search(norm))
    _, fam = _configure_matplotlib(needs_unicode_text=has_vn)

    expr = f"${norm}$"
    prop = FontProperties(family=fam, size=(pt_size or FULL_PT))
    parsed = MathTextParser("agg").parse(expr, dpi=_DPI, prop=prop)
    coverage = np.asarray(parsed.image, dtype=np.uint8)
    img = Image.fromarray(255 - coverage, mode="L").convert("RGB")
    depth = float(parsed.depth)
    if is_underline:
        pad_b = max(4, round(_DPI * 0.02))
        canvas = Image.new("RGB", (img.width, img.height + pad_b), "white")
        canvas.paste(img, (0, 0))
        d = ImageDraw.Draw(canvas)
        lw = max(1, round(_DPI / 180))
        y = img.height + pad_b // 2
        d.line([(0, y), (img.width - 1, y)], fill="black", width=lw)
        img = canvas
        depth += pad_b
    if is_cancel:
        d = ImageDraw.Draw(img)
        lw = max(1, round(_DPI / 160))
        d.line([(1, img.height - 2), (img.width - 2, 1)], fill="black", width=lw)
    if is_boxed:
        pad_box = max(4, round(_DPI * 0.025))
        lw = max(1, round(_DPI / 180))
        img = ImageOps.expand(img, border=pad_box, fill="white")
        d = ImageDraw.Draw(img)
        d.rectangle([(lw, lw), (img.width - 1 - lw, img.height - 1 - lw)], outline="black", width=lw)
        depth += pad_box
    return img, depth


def _render_decorated_token(cmd: str, body: str, label, pt_size: float):
    """Render 1 token trang tri co gian (vector, cung tron, over/underbrace, over/underbracket,
    hoac \\left...\\right va \\frac chua trang tri co gian ben trong)."""
    from PIL import Image, ImageDraw

    em_px = max(12, round(pt_size * _DPI / 72.0))
    gap = max(2, round(em_px * 0.06))

    # 0. Token co chi so duoi/tren dinh kem (vd \overrightarrow{AB}^2, |\overrightarrow{AB}|^2, \overrightarrow{v}_0)
    if cmd == "scripted":
        inner_tok = body
        sub_s, sup_s = label
        base_img, base_depth = _render_decorated_token(inner_tok[0], inner_tok[1], inner_tok[2], pt_size)
        base_ascent = base_img.height - base_depth
        sc_pt = pt_size * 0.72
        sup_img = _render_rich_row(sup_s, pt_size=sc_pt)[0] if sup_s else None
        sub_img = _render_rich_row(sub_s, pt_size=sc_pt)[0] if sub_s else None
        h_gap = max(1, round(em_px * 0.03))
        sc_w = max(sup_img.width if sup_img else 0, sub_img.width if sub_img else 0)
        # Can cao do: sup bam gan dinh chu (khoang 0.55*em tren baseline), sub bam thap hon baseline
        sup_y_rel = -round(base_ascent - max(round(em_px * 0.38), round(base_ascent * 0.52))) - (sup_img.height if sup_img else 0)
        if sup_img is not None:
            # Dat day sup ngang khoang 0.45*base_ascent (hoac 0.42*em) tren baseline, khong de len mui ten
            sup_bottom_above_base = max(round(em_px * 0.42), round(base_ascent * 0.55))
            sup_top_above_base = sup_bottom_above_base + sup_img.height
        else:
            sup_top_above_base = base_ascent
        if sub_img is not None:
            sub_top_above_base = round(em_px * 0.25)
            sub_bottom_below_base = max(0.0, sub_img.height - sub_top_above_base)
        else:
            sub_bottom_below_base = base_depth
        out_ascent = max(base_ascent, sup_top_above_base)
        out_descent = max(base_depth, sub_bottom_below_base)
        out_w = base_img.width + h_gap + sc_w
        out_h = max(1, int(round(out_ascent + out_descent)))
        canvas = Image.new("RGB", (out_w, out_h), "white")
        by = int(round(out_ascent - base_ascent))
        canvas.paste(base_img, (0, max(0, by)))
        sx = base_img.width + h_gap
        if sup_img is not None:
            sy = int(round(out_ascent - sup_top_above_base))
            canvas.paste(sup_img, (sx, max(0, sy)))
        if sub_img is not None:
            uy = int(round(out_ascent - sub_top_above_base))
            canvas.paste(sub_img, (sx, max(0, uy)))
        return canvas, float(out_descent)

    # 0A. Ngoac \left<L> ... \right<R> (hoac |...|, \|...\|) boc bieu thuc co vector/cung/phan so
    if cmd == "lr_fence":
        left_d, right_d = label
        inner_img, inner_depth = _render_rich_row(body, pt_size=pt_size)
        delim_h = max(inner_img.height + round(em_px * 0.08), round(em_px * 1.08))
        left_im = _draw_delimiter(left_d, delim_h, em_px=em_px) if left_d else None
        right_im = _draw_delimiter(right_d, delim_h, em_px=em_px) if right_d else None
        side_gap = max(2, round(em_px * 0.07))
        out_h = max(inner_img.height, delim_h)
        out_w = inner_img.width + (left_im.width + side_gap if left_im else 0) + (right_im.width + side_gap if right_im else 0)
        canvas = Image.new("RGB", (out_w, out_h), "white")
        x = 0
        if left_im is not None:
            canvas.paste(left_im, (x, (out_h - left_im.height) // 2))
            x += left_im.width + side_gap
        iy = (out_h - inner_img.height) // 2
        canvas.paste(inner_img, (x, iy))
        x += inner_img.width
        if right_im is not None:
            x += side_gap
            canvas.paste(right_im, (x, (out_h - right_im.height) // 2))
        extra_bot = out_h - (iy + inner_img.height)
        return canvas, inner_depth + extra_bot

    # 0B. Phan so \frac/\dfrac/\tfrac/\cfrac{num}{den} dong bo 100% co chu Full (1.00*pt) khop MathType tmFRACT va can truc toan hoc voi dau '='
    if cmd == "frac_rich":
        num_img, _ = _render_rich_row(body, pt_size=pt_size)
        den_img, _ = _render_rich_row(label, pt_size=pt_size)
        bar_h = max(2, round(em_px * 0.045))
        vgap = max(3, round(em_px * 0.10))
        hpad = max(3, round(em_px * 0.07))
        out_w = max(num_img.width, den_img.width) + 2 * hpad
        out_h = num_img.height + vgap + bar_h + vgap + den_img.height
        canvas = Image.new("RGB", (out_w, out_h), "white")
        canvas.paste(num_img, ((out_w - num_img.width) // 2, 0))
        bar_y = num_img.height + vgap
        d = ImageDraw.Draw(canvas)
        d.rectangle([(1, bar_y), (out_w - 2, bar_y + bar_h - 1)], fill="black")
        canvas.paste(den_img, ((out_w - den_img.width) // 2, bar_y + bar_h + vgap))
        # Truc giua phan so (bar_y) nam dung truc toan hoc 0.255 * em_px tren baseline (khop dau '=')
        axis_above_base = em_px * _MATH_AXIS_EM
        depth = max(0.0, (out_h - (bar_y + bar_h * 0.5)) - axis_above_base)
        return canvas, depth

    # 0C. Can bac hai / can bac n \sqrt[n]{...} chua vector/cung tron ben trong
    if cmd == "sqrt_rich":
        rad_img, rad_depth = _render_rich_row(body, pt_size=pt_size)
        idx_img = _render_rich_row(label, pt_size=pt_size * 0.62)[0] if (label and label.strip()) else None
        bar_pad_top = max(4, round(em_px * 0.14))
        bar_stroke = max(2, round(em_px * 0.048))
        hook_w = max(14, round(em_px * 0.56))
        rad_pad_l = max(2, round(em_px * 0.06))
        rad_pad_r = max(3, round(em_px * 0.08))
        extra_idx_l = max(0, (idx_img.width - round(hook_w * 0.52))) if idx_img is not None else 0
        total_h = bar_stroke + bar_pad_top + rad_img.height + max(2, round(em_px * 0.04))
        total_w = extra_idx_l + hook_w + rad_pad_l + rad_img.width + rad_pad_r

        # Ve dau can 4x supersampled sac net
        scale = 4
        W_s, H_s = total_w * scale, total_h * scale
        mask = Image.new("L", (W_s, H_s), 255)
        md = ImageDraw.Draw(mask)
        st_thin = max(3, round(bar_stroke * scale * 0.85))
        st_thick = max(4, round(bar_stroke * scale * 1.45))
        x_h0 = (extra_idx_l + round(hook_w * 0.05)) * scale
        x_h1 = (extra_idx_l + round(hook_w * 0.28)) * scale
        x_h2 = (extra_idx_l + round(hook_w * 0.52)) * scale
        x_top = (extra_idx_l + hook_w) * scale
        x_end = (total_w - 1) * scale
        y_top = (bar_stroke // 2 + 1) * scale
        y_mid = round(total_h * 0.58) * scale
        y_bot = (total_h - max(2, round(em_px * 0.05))) * scale
        # Ngan moc trai -> dinh xuong -> chan day -> cheo len -> gach ngang tren
        md.line([(x_h0, y_mid + round(em_px * 0.08) * scale), (x_h1, y_mid)], fill=0, width=st_thin)
        md.line([(x_h1, y_mid), (x_h2, y_bot)], fill=0, width=st_thick)
        md.line([(x_h2, y_bot), (x_top, y_top)], fill=0, width=st_thin)
        md.line([(x_top, y_top), (x_end, y_top)], fill=0, width=st_thin)
        canvas = mask.convert("RGB").resize((total_w, total_h), Image.Resampling.LANCZOS)
        ry = bar_stroke + bar_pad_top
        canvas.paste(rad_img, (extra_idx_l + hook_w + rad_pad_l, ry))
        if idx_img is not None:
            ix = max(0, extra_idx_l + round(hook_w * 0.50) - idx_img.width)
            iy = max(0, round(total_h * 0.54) - idx_img.height - 2)
            canvas.paste(idx_img, (ix, iy))
        extra_bot = total_h - (ry + rad_img.height)
        return canvas, rad_depth + extra_bot

    body_img, body_depth = _render_rich_row(body, pt_size=pt_size)

    # 1. Mui ten vector tren / duoi phu tron 100% chieu rong
    if cmd in ("vec", "overrightarrow", "overleftarrow", "overleftrightarrow", "underrightarrow"):
        direction = {
            "vec": "right", "overrightarrow": "right", "underrightarrow": "right",
            "overleftarrow": "left", "overleftrightarrow": "both",
        }[cmd]
        arr_w = max(body_img.width + round(em_px * 0.06), round(em_px * 0.62))
        arr = _draw_h_arrow(arr_w, direction, em_px)
        out_w = max(body_img.width, arr.width)
        out_h = body_img.height + gap + arr.height
        canvas = Image.new("RGB", (out_w, out_h), "white")
        if cmd == "underrightarrow":
            canvas.paste(body_img, ((out_w - body_img.width) // 2, 0))
            canvas.paste(arr, ((out_w - arr.width) // 2, body_img.height + gap))
            return canvas, body_depth + gap + arr.height
        canvas.paste(arr, ((out_w - arr.width) // 2, 0))
        canvas.paste(body_img, ((out_w - body_img.width) // 2, arr.height + gap))
        return canvas, body_depth

    # 2. Cung tron phu tron 100% chieu rong
    if cmd in ("overparen", "wideparen", "overarc"):
        arc_w = max(body_img.width + round(em_px * 0.08), round(em_px * 0.72))
        arc_img = _draw_h_arc(arc_w, em_px)
        out_w = max(body_img.width, arc_img.width)
        out_h = arc_img.height + gap + body_img.height
        canvas = Image.new("RGB", (out_w, out_h), "white")
        canvas.paste(arc_img, ((out_w - arc_img.width) // 2, 0))
        canvas.paste(body_img, ((out_w - body_img.width) // 2, arc_img.height + gap))
        return canvas, body_depth

    # 2B. Gach ngang tren / duoi \overline{...} / \underline{...} chua phan so / deco (giu 100% co chu)
    if cmd in ("overline_rich", "underline_rich"):
        bar_h = max(2, round(em_px * 0.045))
        bar_gap = max(2, round(em_px * 0.07))
        out_w = body_img.width
        out_h = body_img.height + bar_gap + bar_h
        canvas = Image.new("RGB", (out_w, out_h), "white")
        d = ImageDraw.Draw(canvas)
        if cmd == "overline_rich":
            d.rectangle([(0, 0), (out_w - 1, bar_h - 1)], fill="black")
            canvas.paste(body_img, (0, bar_h + bar_gap))
            return canvas, body_depth
        else:
            canvas.paste(body_img, (0, 0))
            by = body_img.height + bar_gap
            d.rectangle([(0, by), (out_w - 1, by + bar_h - 1)], fill="black")
            return canvas, body_depth + bar_gap + bar_h

    # 3. Ngoac nhon / ngoac vuong ngang tren/duoi + nhan can giua
    is_over = cmd in ("overbrace", "overbracket")
    is_brace = "brace" in cmd
    deco_w = max(body_img.width + round(em_px * 0.08), round(em_px * 0.85))
    deco = _draw_h_brace(deco_w, is_over, em_px) if is_brace else _draw_h_bracket(deco_w, is_over, em_px)
    lbl_img = None
    if label and label.strip():
        lbl_img, _ = _render_rich_row(label, pt_size=pt_size * 0.72)

    lbl_gap = max(3, round(em_px * 0.11))
    out_w = max(body_img.width, deco.width, lbl_img.width if lbl_img else 0)
    if is_over:
        top_h = (lbl_img.height + lbl_gap if lbl_img else 0) + deco.height + gap
        canvas = Image.new("RGB", (out_w, top_h + body_img.height), "white")
        y = 0
        if lbl_img is not None:
            canvas.paste(lbl_img, ((out_w - lbl_img.width) // 2, y))
            y += lbl_img.height + lbl_gap
        canvas.paste(deco, ((out_w - deco.width) // 2, y))
        y += deco.height + gap
        canvas.paste(body_img, ((out_w - body_img.width) // 2, y))
        return canvas, body_depth
    else:
        bot_h = gap + deco.height + (lbl_gap + lbl_img.height if lbl_img else 0)
        canvas = Image.new("RGB", (out_w, body_img.height + bot_h), "white")
        y = 0
        canvas.paste(body_img, ((out_w - body_img.width) // 2, y))
        y += body_img.height + gap
        canvas.paste(deco, ((out_w - deco.width) // 2, y))
        y += deco.height
        if lbl_img is not None:
            y += lbl_gap
            canvas.paste(lbl_img, ((out_w - lbl_img.width) // 2, y))
        return canvas, body_depth + bot_h


def _render_rich_row(latex: str, pt_size: float = None):
    """Render 1 dong LaTeX co ho tro trang tri co gian toan chieu rong + can baseline chinh xac."""
    from PIL import Image

    pt = _active_full_pt(pt_size)
    raw = normalize_latex_common((latex or "").strip())
    if not raw:
        return Image.new("RGB", (1, 1), "white"), 0.0
    if _STRETCHY_DECO_RE.search(raw) or _RICH_TRIG_RE.search(raw):
        tokens = _tokenize_top_level_stretchy(raw)
        has_deco = any(tok[0] != "text" for tok in tokens)
        if has_deco:
            parts = []
            for tok in tokens:
                if tok[0] == "text":
                    parts.append(_render_plain_mathtext(tok[1], pt_size=pt))
                else:
                    parts.append(_render_decorated_token(tok[0], tok[1], tok[2], pt))
            if len(parts) == 1:
                return parts[0]
            em_px = max(12, round(pt * _DPI / 72.0))
            base_gap = max(2, round(em_px * 0.055))
            gaps = []
            for idx in range(len(tokens) - 1):
                nxt = tokens[idx + 1]
                if nxt[0] == "text" and nxt[1].lstrip().startswith((",", ";", ".", ")", "]", ":")):
                    gaps.append(max(1, base_gap // 3))
                else:
                    gaps.append(base_gap)
            max_ascent = max(im.height - d for im, d in parts)
            max_descent = max(0.0, max(d for _, d in parts))
            total_w = sum(im.width for im, _ in parts) + sum(gaps)
            total_h = max(1, int(round(max_ascent + max_descent)))
            canvas = Image.new("RGB", (total_w, total_h), "white")
            x = 0
            for idx, (im, d) in enumerate(parts):
                ascent = im.height - d
                y = int(round(max_ascent - ascent))
                canvas.paste(im, (x, max(0, y)))
                x += im.width + (gaps[idx] if idx < len(gaps) else 0)
            return canvas, float(max_descent)
    return _render_plain_mathtext(raw, pt_size=pt)


def _render_math_row(latex: str, pt_size: float = None):
    """Render mot cong thuc bang dung engine preview chinh.

    Tra ve (PIL.Image RGB, depth_px). Ham nay duoc dung cho ca cong thuc thuong
    va tung dong/o cua cases, aligned, matrix de khong roi vao fallback chu tho.
    """
    from PIL import ImageOps

    img, depth = _render_rich_row(latex, pt_size=_active_full_pt(pt_size))
    if _PAD_PX:
        img = ImageOps.expand(img, border=_PAD_PX, fill="white")
    return img, depth + _PAD_PX




def _split_top_level(text: str, separator: str) -> list[str]:
    """Tach chuoi theo separator o ngoai cac nhom { } va cac moi truong \\begin{...}...\\end{...}."""
    parts, current = [], []
    depth = 0
    env_depth = 0
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}" and depth:
            depth -= 1
        elif c == "\\" and text.startswith(r"\begin{", i):
            env_depth += 1
        elif c == "\\" and text.startswith(r"\end{", i) and env_depth > 0:
            env_depth -= 1
        if depth == 0 and env_depth == 0 and text.startswith(separator, i):
            parts.append("".join(current).strip())
            current = []
            i += len(separator)
            if separator == r"\\" and i < n and text[i] == "[":
                close = text.find("]", i + 1)
                if close >= 0:
                    i = close + 1
            continue
        current.append(c)
        i += 1
    parts.append("".join(current).strip())
    return parts


def _load_fallback_font(size_px: int):
    """Tai font du phong dung co chu (uu tien Times New Roman / Arial tren Windows)."""
    from PIL import ImageFont
    for candidate in (
        "times.ttf",
        r"C:\Windows\Fonts\times.ttf",
        "Times New Roman.ttf",
        "Tinos-Regular.ttf",
        "LiberationSerif-Regular.ttf",
        "DejaVuSerif.ttf",
        "arial.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "segoeui.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size_px)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size=size_px)
    except TypeError:
        return ImageFont.load_default()


def _render_cell(latex: str, pt_size: float = None):
    """Dung chinh renderer TNR13/dynamic pt cho tung o cua he/matrix (ho tro ca moi truong long/noi tiep)."""
    pt = _active_full_pt(pt_size)
    if _ENV_RE.search(latex or ""):
        env_res = _render_environment(latex, pt_size=pt)
        if env_res is not None:
            img, _w_pt, _h_pt, depth_pt = env_res
            return img, float(depth_pt) * float(_DPI) / 72.0
    try:
        return _render_math_row(latex, pt_size=pt)
    except Exception:
        from PIL import Image, ImageDraw

        size_px = max(12, round(pt * _DPI / 72.0))
        font = _load_fallback_font(size_px)
        text = latex or ""
        tmp = Image.new("RGB", (10, 10), "white")
        box = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=font)
        image = Image.new(
            "RGB",
            (max(1, box[2] - box[0] + 8), max(1, box[3] - box[1] + 8)),
            "white",
        )
        ImageDraw.Draw(image).text((4, 2), text, fill="black", font=font)
        return image, image.height * 0.22


def _pil_delimiter_font(size_px: int):
    from PIL import ImageFont

    candidates = [
        os.getenv("MATHTYPE_BRACE_FONT", "").strip(),
        "STIXGeneral.ttf",
        "STIXSizeOneSym-Regular.ttf",
        "Tinos-Regular.ttf",
        "LiberationSerif-Regular.ttf",
        "DejaVuSerif.ttf",
    ]
    for name in candidates:
        if not name:
            continue
        try:
            return ImageFont.truetype(name, size_px)
        except Exception:
            pass
    return ImageFont.load_default()


def _draw_delimiter(char: str, target_h: int, em_px: int = None):
    """Ve dau phan cach cho khoi nhieu dong.

    Luu y quan trong: khong phong to truc tiep ky tu "{" tu font text,
    vi cach do lam ngoac bi dam va day. Thay vao do, ngoac nhon duoc ve
    bang duong cong o do phan giai cao roi thu nho lai, cho net manh va
    giong preview MathType hon.
    """
    from PIL import Image, ImageDraw

    def _draw_curly(is_right: bool, h: int):
        scale = 4
        out_h = max(8, int(h))
        out_w = max(8, round(out_h * _CASES_BRACE_WIDTH_RATIO))
        H = out_h * scale
        W = out_w * scale
        stroke = max(3, round(H * _CASES_BRACE_STROKE_RATIO))

        def mirror_x(x: float) -> float:
            return (W - 1 - x) if is_right else x

        def cubic(p0, p1, p2, p3, n=32):
            pts = []
            for i in range(n + 1):
                t = i / n
                mt = 1.0 - t
                x = (mt**3)*p0[0] + 3*(mt**2)*t*p1[0] + 3*mt*(t**2)*p2[0] + (t**3)*p3[0]
                y = (mt**3)*p0[1] + 3*(mt**2)*t*p1[1] + 3*mt*(t**2)*p2[1] + (t**3)*p3[1]
                pts.append((mirror_x(x), y))
            return pts

        w = float(W - 1)
        h2 = float(H - 1)
        segments = [
            ((0.82*w, 0.00*h2), (0.45*w, 0.02*h2), (0.37*w, 0.17*h2), (0.48*w, 0.28*h2)),
            ((0.48*w, 0.28*h2), (0.56*w, 0.36*h2), (0.34*w, 0.45*h2), (0.12*w, 0.50*h2)),
            ((0.12*w, 0.50*h2), (0.34*w, 0.55*h2), (0.56*w, 0.64*h2), (0.48*w, 0.72*h2)),
            ((0.48*w, 0.72*h2), (0.37*w, 0.83*h2), (0.45*w, 0.98*h2), (0.82*w, 1.00*h2)),
        ]

        img = Image.new('L', (W, H), 255)
        draw = ImageDraw.Draw(img)
        points = []
        for idx, seg in enumerate(segments):
            pts = cubic(*seg, n=36)
            if idx:
                pts = pts[1:]
            points.extend(pts)
        draw.line(points, fill=0, width=stroke, joint='curve')
        # Nhan nhe vi ngoac MathType co chan gap o giua.
        cx = mirror_x(0.12*w)
        draw.line([(cx, 0.472*h2), (cx, 0.528*h2)], fill=0, width=stroke)

        rgb = img.convert('RGB').resize((out_w, out_h), Image.Resampling.LANCZOS)
        return rgb

    def _draw_paren(is_right: bool, h: int, em_px: int):
        """Ve ngoac don ( va ) bang hinh luoi liem Bezier 4x supersampled:
        net thanh manh o 2 dau, phinh nhe chuan MathType/Times, khong bao gio bi dam khi keo cao."""
        scale = 4
        out_h = max(8, int(h))
        # Chieu rong ty le hop ly theo em_px va chieu cao (giong MathType expanding paren)
        out_w = max(7, min(round(em_px * 0.36 + out_h * 0.04), round(out_h * 0.28)))
        H = out_h * scale
        W = out_w * scale

        def mx(x: float) -> float:
            return (W - 1 - x) if is_right else x

        def cubic(p0, p1, p2, p3, n=40):
            pts = []
            for i in range(n + 1):
                t = i / n
                mt = 1.0 - t
                x = (mt**3) * p0[0] + 3 * (mt**2) * t * p1[0] + 3 * mt * (t**2) * p2[0] + (t**3) * p3[0]
                y = (mt**3) * p0[1] + 3 * (mt**2) * t * p1[1] + 3 * mt * (t**2) * p2[1] + (t**3) * p3[1]
                pts.append((mx(x), y))
            return pts

        w = float(W - 1)
        h2 = float(H - 1)
        # Do day net giua chuan ~ 0.062 * em_px (khong phong theo H), dau nhon thanh manh
        belly = max(2.2 * scale, min(w * 0.34, em_px * 0.062 * scale))
        tip = max(0.8 * scale, belly * 0.32)

        # Duong cong mep ngoai (trai) tu dinh tren -> day duoi
        outer = cubic(
            (w * 0.88, h2 * 0.01),
            (w * 0.14, h2 * 0.22),
            (w * 0.14, h2 * 0.78),
            (w * 0.88, h2 * 0.99),
            n=48,
        )
        # Duong cong mep trong (phai) tu day duoi -> dinh tren (lech theo do day belly)
        inner = cubic(
            (w * 0.88 + tip * 0.35, h2 * 0.99 - tip * 0.4),
            (w * 0.14 + belly, h2 * 0.77),
            (w * 0.14 + belly, h2 * 0.23),
            (w * 0.88 + tip * 0.35, h2 * 0.01 + tip * 0.4),
            n=48,
        )
        poly = outer + inner
        img = Image.new("L", (W, H), 255)
        draw = ImageDraw.Draw(img)
        draw.polygon(poly, fill=0)
        return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)

    def _draw_angle(is_right: bool, h: int, em_px: int):
        """Ve ngoac nhon goc < va > (\\langle, \\rangle) net thanh 4x supersampled."""
        scale = 4
        out_h = max(8, int(h))
        out_w = max(8, min(round(em_px * 0.36 + out_h * 0.04), round(out_h * 0.30)))
        H, W = out_h * scale, out_w * scale
        stroke = max(3, round(em_px * 0.048 * scale))
        def mx(x: float) -> float:
            return (W - 1 - x) if is_right else x
        img = Image.new("L", (W, H), 255)
        draw = ImageDraw.Draw(img)
        pts = [
            (mx(W * 0.85), H * 0.02),
            (mx(W * 0.16), H * 0.50),
            (mx(W * 0.85), H * 0.98),
        ]
        draw.line(pts, fill=0, width=stroke, joint="miter")
        return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)

    def _draw_square_family(ch: str, h: int, em_px: int):
        """Ve [, ], ⌊, ⌋, ⌈, ⌉ net thanh 4x supersampled."""
        scale = 4
        out_h = max(8, int(h))
        out_w = max(6, min(round(em_px * 0.24 + out_h * 0.02), round(out_h * 0.20)))
        H, W = out_h * scale, out_w * scale
        stroke = max(3, round(em_px * 0.048 * scale))
        is_right = ch in ("]", "⌋", "⌉")
        has_top = ch in ("[", "]", "⌈", "⌉")
        has_bot = ch in ("[", "]", "⌊", "⌋")
        x_bar = (W - 1 - stroke // 2) if is_right else (stroke // 2)
        x_end = 0 if is_right else (W - 1)
        y_top = stroke // 2
        y_bot = H - 1 - stroke // 2
        img = Image.new("L", (W, H), 255)
        draw = ImageDraw.Draw(img)
        draw.line([(x_bar, y_top), (x_bar, y_bot)], fill=0, width=stroke)
        if has_top:
            draw.line([(x_bar, y_top), (x_end, y_top)], fill=0, width=stroke)
        if has_bot:
            draw.line([(x_bar, y_bot), (x_end, y_bot)], fill=0, width=stroke)
        return img.convert("RGB").resize((out_w, out_h), Image.Resampling.LANCZOS)

    target_h = max(4, int(target_h))
    em_px_ref = max(12, int(em_px)) if em_px else max(12, round(_active_full_pt() * _DPI / 72.0))
    if char == "|":
        width = max(2, min(round(em_px_ref * 0.065), max(2, round(target_h * 0.022))))
        return Image.new("RGB", (width, target_h), "black")
    if char == "||":
        bar_w = max(2, min(round(em_px_ref * 0.060), max(2, round(target_h * 0.020))))
        gap = max(2, round(em_px_ref * 0.065))
        img = Image.new("RGB", (2 * bar_w + gap, target_h), "white")
        img.paste(Image.new("RGB", (bar_w, target_h), "black"), (0, 0))
        img.paste(Image.new("RGB", (bar_w, target_h), "black"), (bar_w + gap, 0))
        return img
    if char == "(":
        return _draw_paren(False, target_h, em_px_ref)
    if char == ")":
        return _draw_paren(True, target_h, em_px_ref)
    if char in ("[", "]", "⌊", "⌋", "⌈", "⌉"):
        return _draw_square_family(char, target_h, em_px_ref)
    if char in ("⟨", "⟩"):
        return _draw_angle(char == "⟩", target_h, em_px_ref)
    if char == '{':
        return _draw_curly(False, target_h)
    if char == '}':
        return _draw_curly(True, target_h)

    font = _pil_delimiter_font(max(18, round(target_h * 1.06)))
    temp = Image.new("RGB", (target_h * 2 + 40, target_h * 2 + 40), "white")
    draw = ImageDraw.Draw(temp)
    box = draw.textbbox((0, 0), char, font=font)
    draw.text((4 - box[0], 2 - box[1]), char, fill="black", font=font)
    inverse = temp.convert("L").point(lambda value: 255 - value)
    bbox = inverse.getbbox()
    if not bbox:
        return Image.new("RGB", (max(3, target_h // 10), target_h), "white")
    glyph = temp.crop(bbox)
    if glyph.height != target_h and glyph.height > 0:
        ratio = target_h / glyph.height
        glyph = glyph.resize(
            (max(1, round(glyph.width * ratio)), target_h),
            Image.Resampling.LANCZOS,
        )
    return glyph


_SUPPORTED_ENVS = (
    "cases|aligned|alignedat|align\\*?|gather\\*?|split|array|matrix|smallmatrix|"
    "pmatrix|bmatrix|vmatrix|Vmatrix|Bmatrix"
)
_BEGIN_ENV_RE = re.compile(rf"\\begin\{{(?P<env>{_SUPPORTED_ENVS})\}}")


def _find_first_environment(latex: str):
    """Tim moi truong \\begin{env}...\\end{env} dau tien, ho tro ca long cung ten."""
    s = latex or ""
    m = _BEGIN_ENV_RE.search(s)
    if not m:
        return None
    env = m.group("env")
    begin_tok = f"\\begin{{{env}}}"
    end_tok = f"\\end{{{env}}}"
    pos = m.end()
    depth = 1
    while pos < len(s):
        nb = s.find(begin_tok, pos)
        ne = s.find(end_tok, pos)
        if ne < 0:
            return None
        if nb != -1 and nb < ne:
            depth += 1
            pos = nb + len(begin_tok)
        else:
            depth -= 1
            if depth == 0:
                return env, m.start(), m.end(), ne, ne + len(end_tok)
            pos = ne + len(end_tok)
    return None


def _render_environment(latex: str, pt_size: float = None):
    """Render rieng cases/aligned/align/gather/split/matrix/Vmatrix/Bmatrix/array,
    co bao toan tien to/hau to (vd 'f(x) = \\begin{cases}...') va ngoac \\left/\\right ngoai."""
    import math
    from PIL import Image

    pt = _active_full_pt(pt_size)
    found = _find_first_environment(latex or "")
    if not found:
        return None

    raw_env, env_start, body_start, body_end, env_end = found
    env = raw_env.rstrip("*").lower()
    body = (latex or "")[body_start:body_end]
    prefix = (latex or "")[:env_start].strip()
    suffix = (latex or "")[env_end:].strip()

    # Kiem tra ngoac \left<L> ... \right<R> boc ngay ngoai moi truong (vd he phuong trinh array)
    outer_left = None
    outer_right = None
    m_l = re.search(r"\\left\s*(\\\{|\\\}|\\\||\\Vert|\\lvert|\\rvert|[\(\[\{\|\.\]\)])$", prefix)
    if m_l:
        tok_l = m_l.group(1)
        outer_left = {"\\{": "{", "\\}": "}", "\\|": "||", "\\Vert": "||", ".": None}.get(tok_l, tok_l)
        prefix = prefix[:m_l.start()].strip()
    m_r = re.match(r"^\\right\s*(\\\{|\\\}|\\\||\\Vert|\\lvert|\\rvert|[\)\]\}\|\.\[\(])", suffix)
    if m_r:
        tok_r = m_r.group(1)
        outer_right = {"\\{": "{", "\\}": "}", "\\|": "||", "\\Vert": "||", ".": None}.get(tok_r, tok_r)
        suffix = suffix[m_r.end():].strip()

    if env == "array":
        body = re.sub(r"^\s*\{[^{}]*\}\s*", "", body, count=1)

    raw_rows = [row for row in _split_top_level(body, r"\\") if row]
    # Loai bo \hline trong preview cell
    cleaned_rows = []
    for r in raw_rows:
        r2 = re.sub(r"\\hline\b", "", r).strip()
        if r2:
            cleaned_rows.append(r2)
    raw_rows = cleaned_rows or [body.strip()]
    rows = [_split_top_level(row, "&") for row in raw_rows]
    ncols = max(1, max(len(row) for row in rows))
    rows = [row + [""] * (ncols - len(row)) for row in rows]

    rendered = []
    col_widths = [1] * ncols
    row_heights = []
    for row in rows:
        out_row = []
        row_h = 1
        for col, cell in enumerate(row):
            image, depth_px = _render_cell(cell, pt_size=pt) if cell.strip() else (Image.new("RGB", (1, 1), "white"), 0.0)
            out_row.append((image, depth_px))
            col_widths[col] = max(col_widths[col], image.width)
            row_h = max(row_h, image.height)
        rendered.append(out_row)
        row_heights.append(row_h)

    em_px = max(1, round(pt * _DPI / 72.0))
    row_gap = max(3, round(em_px * _CASES_ROW_GAP_EM))
    if env == "cases":
        col_gap = max(4, round(em_px * _CASES_COL_GAP_EM))
    elif env in ("aligned", "alignedat", "align", "split"):
        col_gap = max(2, round(em_px * 0.10))
    else:
        col_gap = max(4, round(em_px * 0.36))

    content_w = sum(col_widths) + col_gap * max(0, ncols - 1)
    content_h = sum(row_heights) + row_gap * max(0, len(rows) - 1)
    content = Image.new("RGB", (content_w, content_h), "white")
    y = 0
    for row_index, row in enumerate(rendered):
        x = 0
        for col, (image, _) in enumerate(row):
            if env in ("aligned", "alignedat", "align", "split") and col % 2 == 0:
                dx = col_widths[col] - image.width
            elif env in ("matrix", "smallmatrix", "pmatrix", "bmatrix", "vmatrix", "array", "gather"):
                dx = (col_widths[col] - image.width) // 2
            else:
                dx = 0
            dy = (row_heights[row_index] - image.height) // 2
            content.paste(image, (x + dx, y + dy))
            x += col_widths[col] + col_gap
        y += row_heights[row_index] + row_gap

    fence_map = {
        "cases": ("{", None),
        "pmatrix": ("(", ")"),
        "bmatrix": ("[", "]"),
        "vmatrix": ("|", "|"),
        "Vmatrix": ("||", "||"),
        "Bmatrix": ("{", "}"),
    }
    left_char, right_char = fence_map.get(raw_env, (outer_left, outer_right))
    if left_char is None and outer_left is not None:
        left_char = outer_left
    if right_char is None and outer_right is not None:
        right_char = outer_right

    brace_overhang = max(1, round(em_px * _CASES_BRACE_OVERHANG_EM)) if (left_char in ("{", "}") or right_char in ("{", "}")) else 0
    delimiter_h = content_h + 2 * brace_overhang
    left = _draw_delimiter(left_char, delimiter_h, em_px=em_px) if left_char else None
    right = _draw_delimiter(right_char, delimiter_h, em_px=em_px) if right_char else None
    side_gap = max(2, round(em_px * _CASES_SIDE_GAP_EM))

    pre_pair = _render_cell(prefix, pt_size=pt) if prefix else None
    suf_pair = _render_cell(suffix, pt_size=pt) if suffix else None
    pre_img, pre_depth = pre_pair if pre_pair else (None, 0.0)
    suf_img, suf_depth = suf_pair if suf_pair else (None, 0.0)

    env_h = max(content.height, delimiter_h)
    pre_axis_y = ((pre_img.height - pre_depth) - em_px * _MATH_AXIS_EM) if pre_img is not None else 0.0
    suf_axis_y = ((suf_img.height - suf_depth) - em_px * _MATH_AXIS_EM) if suf_img is not None else 0.0
    above_h = max(
        env_h * 0.5,
        pre_axis_y if pre_img is not None else 0.0,
        suf_axis_y if suf_img is not None else 0.0,
    )
    below_h = max(
        env_h * 0.5,
        (pre_img.height - pre_axis_y) if pre_img is not None else 0.0,
        (suf_img.height - suf_axis_y) if suf_img is not None else 0.0,
    )
    inner_h = max(1, int(math.ceil(above_h + below_h)))
    width = content.width + 2 * _PAD_PX
    if pre_img is not None:
        width += pre_img.width + side_gap
    if left is not None:
        width += left.width + side_gap
    if right is not None:
        width += right.width + side_gap
    if suf_img is not None:
        width += suf_img.width + side_gap

    out = Image.new("RGB", (width, inner_h + 2 * _PAD_PX), "white")
    axis_y = _PAD_PX + above_h
    content_y = max(0, min(out.height - content.height, int(round(axis_y - content.height * 0.5))))
    delimiter_y = max(0, min(out.height - delimiter_h, int(round(axis_y - delimiter_h * 0.5))))
    x = _PAD_PX
    if pre_img is not None:
        py = max(0, min(out.height - pre_img.height, int(round(axis_y - pre_axis_y))))
        out.paste(pre_img, (x, py))
        x += pre_img.width + side_gap
    if left is not None:
        out.paste(left, (x, delimiter_y))
        x += left.width + side_gap
    out.paste(content, (x, content_y))
    x += content.width
    if right is not None:
        x += side_gap
        out.paste(right, (x, delimiter_y))
        x += right.width
    if suf_img is not None:
        sy = max(0, min(out.height - suf_img.height, int(round(axis_y - suf_axis_y))))
        x += side_gap
        out.paste(suf_img, (x, sy))

    pt_per_px = 72.0 / float(_DPI)
    width_pt = max(1.0, out.width * pt_per_px)
    height_pt = max(1.0, out.height * pt_per_px)
    baseline_y = axis_y + em_px * _MATH_AXIS_EM
    depth_pt = max(0.0, (out.height - baseline_y) * pt_per_px)
    return out, width_pt, height_pt, depth_pt

def render_formula(latex: str, full_pt: float = None):
    """Tra ve (img RGB, width_pt, height_pt, depth_pt).

    Mac dinh dung che do hybrid: MathJax chi cho cases, matrix, integral va
    cau truc phuc tap; cong thuc thuong dung MathText nhanh hon. Neu Node/MathJax/CairoSVG khong san sang, tu dong roi ve
    renderer Matplotlib cu de backend van tra file Word thay vi loi ca request.
    """
    pt = _active_full_pt(full_pt)
    engine = os.getenv("MATHTYPE_RENDER_ENGINE", "hybrid").strip().lower()
    use_mathjax = (
        engine in ("mathjax", "all")
        or (engine in ("hybrid", "auto") and _needs_mathjax(latex or ""))
    )
    if use_mathjax:
        try:
            from mathjax_renderer import render_mathjax
            return render_mathjax(latex or "", pt, _DPI, _PAD_PX)
        except Exception:
            # Fallback ben duoi la co chu y; khong de loi preview lam hong OLE.
            pass

    environment = _render_environment(latex or "", pt_size=pt)
    if environment is not None:
        return environment
    try:
        img, depth_px = _render_math_row(latex, pt_size=pt)
        pt_per_px = 72.0 / float(_DPI)
        width_pt = max(1.0, img.width * pt_per_px)
        height_pt = max(1.0, img.height * pt_per_px)
        depth_pt = max(0.0, depth_px * pt_per_px)
        return img, width_pt, height_pt, depth_pt

    except Exception:
        # Fallback chi de khong lam hong ca file khi gap LaTeX MathText chua ho tro.
        from PIL import Image, ImageDraw

        size_px = max(12, round(pt * _DPI / 72.0))
        font = _load_fallback_font(size_px)

        text = latex or ""
        tmp = Image.new("RGB", (10, 10), "white")
        draw = ImageDraw.Draw(tmp)
        box = draw.textbbox((0, 0), text, font=font)
        w = max(1, box[2] - box[0] + 2 * _PAD_PX + 4)
        h = max(1, box[3] - box[1] + 2 * _PAD_PX + 4)
        img = Image.new("RGB", (w, h), "white")
        ImageDraw.Draw(img).text((_PAD_PX + 2, _PAD_PX + 1), text,
                                 fill="black", font=font)
        pt_per_px = 72.0 / float(_DPI)
        return img, w * pt_per_px, h * pt_per_px, h * pt_per_px * 0.22


def render_pil(latex: str):
    return render_formula(latex)[0]


def render_png(latex: str):
    img = render_pil(latex)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue(), img.width, img.height


def render_info() -> dict:
    """Thong tin huu ich de health-check/debug tren Render."""
    info = {
        "full_pt": FULL_PT,
        "dpi": _DPI,
        "pad_px": _PAD_PX,
        "engine": os.getenv("MATHTYPE_RENDER_ENGINE", "hybrid"),
        "legacy_font_family": _font_family(),
        "preview_style": _preview_style(),
        "legacy_environments": True,
    }
    try:
        from mathjax_renderer import mathjax_info
        info["mathjax"] = mathjax_info()
    except Exception as exc:
        info["mathjax"] = {"available": False, "error": str(exc)}
    return info
