# -*- coding: utf-8 -*-
r"""
latex2mtef.py -- Parser LaTeX (math) -> cay MtAST day du cho MTEF v5 (MathType 7).

Nang cap v2.0 (khac phuc triet de loi lech khi nhay dup MathType):
  - Dau tren/duoi dau: \vec, \overrightarrow, \overleftarrow, \overleftrightarrow,
    \underrightarrow (tmVEC), \overparen/\wideparen/\overset{\frown} (tmARC),
    \widehat/\hat (tmHAT), \widetilde/\tilde (tmTILDE), \overline/\bar (tmOBAR),
    \underline (tmUBAR), \dot/\ddot/\dddot (EMBEL), \acute/\grave/\check/\breve/\mathring,
    \overbrace/\underbrace (tmHBRACE), \overbracket/\underbracket (tmHBRACK),
    \overset/\underset/\stackrel (tmLIM), \xrightarrow/\xleftarrow (tmARROW),
    \cancel/\bcancel/\xcancel (tmSTRIKE), \boxed (tmBOX).
  - Ngoac & Phan cach: tmBAR dung Symbol 0x7C (chong loi '(' cua MT Extra),
    tmDBAR (\|...\|, \lVert...\rVert), tmFLOOR, tmCEILING, tmANGLE,
    tmINTERVAL ([0;1), (0;1], ]0;1[), ngoac 1 ben (\left\{...\right., \left....\right|),
    tri tuyet doi long nhau (||x|-1|), \big/\Big/\bigg/\Bigg.
  - Ma tran & He phuong trinh: MATRIX (0x05) chuan cho pmatrix/bmatrix/vmatrix/
    Vmatrix/Bmatrix/matrix/smallmatrix/array (ho tro c|c va \hline) va cases 2 cot;
    ho tro align/aligned/gather/split, \binom/\choose, \substack.
  - Toan tu lon: tmINTEG (\int, \iint, \iiint, \oint), tmSUM, tmPROD, tmCOPROD,
    tmUNION, tmINTER, tmSUMOP (\bigoplus, \bigotimes, \bigvee, \bigwedge),
    tmLIM (\lim, \max, \min, \sup, \inf).
  - Bang ky hieu day du 3 tang (MTCode + Typeface + bits8 chuan Symbol & MT Extra):
    du 8 bien the Hy Lap (\varepsilon, \varphi, \vartheta, \varpi, \varrho, \varsigma,
    \upsilon, \Upsilon), tap so \mathbb{R,N,Z,Q,C} (MT Extra Rbb..Nbb), tap hop,
    logic, hinh hoc (\triangle, \sim, \cong, \parallel, \mid, \nmid), mui ten hoa hoc
    (\uparrow, \downarrow, \rightleftharpoons), dau ba cham (\dots..\ddots),
    prime (f', f''), khoang trang trong \text{...}, \pmod/\bmod, \prescript, \color.
"""
import re
from latex_normalize import normalize_latex_common, normalize_sqrt_groups
from record import (
    CharTypeface, SelectorType, RecordType, OptionType, EmbellType,
    MtPile, MtAST,
)
from mtef_encode import (
    Char, text_char, function_text, Tmpl, frac, sup, sub, subsup,
    sqrt, nth_root, fenced, hat, vec, arc, tilde, overbar, underbar,
    hbrace, hbrack, lim_tmpl, arrow_tmpl, bigop, interval, strike, boxed,
    matrix, pack_parts, embell_char, color_def, color_ref, Line, equation,
)

LC  = CharTypeface.fnLCGREEK
UC  = CharTypeface.fnUCGREEK
SY  = CharTypeface.fnSYMBOL
TX  = CharTypeface.fnTEXT
VAR = CharTypeface.fnVARIABLE
FN  = CharTypeface.fnFUNCTION
VEC = CharTypeface.fnVECTOR
NUM = CharTypeface.fnNUMBER
ME  = CharTypeface.fnMTEXTRA

FUNCTION_COMMANDS = {
    "sin", "cos", "tan", "cot", "sec", "csc",
    "arcsin", "arccos", "arctan",
    "sinh", "cosh", "tanh",
    "log", "ln", "lg", "exp", "lim", "max", "min", "sup", "inf",
    "det", "gcd", "lcm", "ker", "arg", "deg", "dim", "hom", "Pr", "mod",
}
LIMIT_COMMANDS = {"lim", "max", "min", "sup", "inf", "limsup", "liminf"}

STYLE_COMMANDS = {
    "mathrm": TX, "textrm": TX, "text": TX, "mbox": TX, "operatorname": FN,
    "mathit": VAR, "mathbf": VEC, "textbf": VEC, "boldsymbol": VEC, "bm": VEC,
}
IGNORE_COMMANDS = {"limits", "nolimits", "displaystyle", "textstyle", "scriptstyle", "scriptscriptstyle"}
SIZE_DELIM_COMMANDS = {
    "big", "Big", "bigg", "Bigg",
    "bigl", "Bigl", "biggl", "Biggl",
    "bigr", "Bigr", "biggr", "Biggr",
    "bigm", "Bigm", "biggm", "Biggm",
}
SPACE_COMMANDS = {
    ",": 1, ";": 1, ":": 1, " ": 1, "thinspace": 1, "enspace": 1,
    "quad": 2, "qquad": 3, "!": 0,
}
ESCAPED_CHARS = {
    "{": "{", "}": "}", "%": "%", "#": "#", "_": "_",
    "&": "&", "$": "$", "\\": "\\",
}

# Hy Lap thuong -> (mtcode, bits8 trong Adobe Symbol)
SYMBOLS_LC = {
    "alpha":      (0x03B1, 0x61),
    "beta":       (0x03B2, 0x62),
    "gamma":      (0x03B3, 0x67),
    "delta":      (0x03B4, 0x64),
    "epsilon":    (0x03B5, 0x65),
    "varepsilon": (0x03B5, 0x65),
    "zeta":       (0x03B6, 0x7A),
    "eta":        (0x03B7, 0x68),
    "theta":      (0x03B8, 0x71),
    "vartheta":   (0x03D1, 0x4A),
    "iota":       (0x03B9, 0x69),
    "kappa":      (0x03BA, 0x6B),
    "lambda":     (0x03BB, 0x6C),
    "mu":         (0x03BC, 0x6D),
    "nu":         (0x03BD, 0x6E),
    "xi":         (0x03BE, 0x78),
    "pi":         (0x03C0, 0x70),
    "varpi":      (0x03D6, 0x76),
    "rho":        (0x03C1, 0x72),
    "varrho":     (0x03C1, 0x72),
    "sigma":      (0x03C3, 0x73),
    "varsigma":   (0x03C2, 0x56),
    "tau":        (0x03C4, 0x74),
    "upsilon":    (0x03C5, 0x75),
    "phi":        (0x03D5, 0x6A),
    "varphi":     (0x03C6, 0x66),
    "chi":        (0x03C7, 0x63),
    "psi":        (0x03C8, 0x79),
    "omega":      (0x03C9, 0x77),
}
# Giu alias cu de tuong thich nguoc
SYMBOLS = {k: v[0] for k, v in SYMBOLS_LC.items()}

# Hy Lap hoa -> (mtcode, bits8 trong Adobe Symbol)
SYMBOLS_UC_FULL = {
    "Gamma":   (0x0393, 0x47),
    "Delta":   (0x0394, 0x44),
    "Theta":   (0x0398, 0x51),
    "Lambda":  (0x039B, 0x4C),
    "Xi":      (0x039E, 0x58),
    "Pi":      (0x03A0, 0x50),
    "Sigma":   (0x03A3, 0x53),
    "Upsilon": (0x03A5, 0x55),
    "Phi":     (0x03A6, 0x46),
    "Psi":     (0x03A8, 0x59),
    "Omega":   (0x03A9, 0x57),
}
SYMBOLS_UC = {k: v[0] for k, v in SYMBOLS_UC_FULL.items()}

# Bang ky hieu toan hoc 3 tang: cmd -> (mtcode, typeface, bits8)
# Moi ma bits8 trong SY (0x86) da doi chieu Adobe Symbol, trong ME (0x8B) da doi chieu mtextra.ttf.
SYMBOLS_SPEC = {
    # --- Phep toan & Quan he (Symbol font 0x86) ---
    "times":              (0x00D7, SY, 0xB4),
    "div":                (0x00F7, SY, 0xB8),
    "pm":                 (0x00B1, SY, 0xB1),
    "cdot":               (0x22C5, SY, 0xD7),
    "bullet":             (0x2022, SY, 0xB7),
    "ast":                (0x2217, SY, 0x2A),
    "oplus":              (0x2295, SY, 0xC5),
    "otimes":             (0x2297, SY, 0xC4),
    "leq":                (0x2264, SY, 0xA3),
    "le":                 (0x2264, SY, 0xA3),
    "leqslant":           (0x2264, SY, 0xA3),
    "geq":                (0x2265, SY, 0xB3),
    "ge":                 (0x2265, SY, 0xB3),
    "geqslant":           (0x2265, SY, 0xB3),
    "neq":                (0x2260, SY, 0xB9),
    "ne":                 (0x2260, SY, 0xB9),
    "lt":                 (0x003C, SY, 0x3C),
    "gt":                 (0x003E, SY, 0x3E),
    "approx":             (0x2248, SY, 0xBB),
    "equiv":              (0x2261, SY, 0xBA),
    "sim":                (0x223C, SY, 0x7E),
    "cong":               (0x2245, SY, 0x40),
    "propto":             (0x221D, SY, 0xB5),
    "perp":               (0x22A5, SY, 0x5E),
    "bot":                (0x22A5, SY, 0x5E),
    # \mid: dung ASCII 0x007C trong Symbol (fp=0x7C) de chong triet de loi hinh thoi ◆!
    "mid":                (0x007C, SY, 0x7C),
    "angle":              (0x2220, SY, 0xD0),
    "infty":              (0x221E, SY, 0xA5),
    "partial":            (0x2202, SY, 0xB6),
    "nabla":              (0x2207, SY, 0xD1),
    # Tap hop (Symbol)
    "in":                 (0x2208, SY, 0xCE),
    "notin":              (0x2209, SY, 0xCF),
    "ni":                 (0x220B, SY, 0x27),
    "owns":               (0x220B, SY, 0x27),
    "subset":             (0x2282, SY, 0xCC),
    "subseteq":           (0x2286, SY, 0xCD),
    "supset":             (0x2283, SY, 0xC9),
    "supseteq":           (0x2287, SY, 0xCA),
    "nsubset":            (0x2284, SY, 0xCB),
    "cup":                (0x222A, SY, 0xC8),
    "cap":                (0x2229, SY, 0xC7),
    "emptyset":           (0x2205, SY, 0xC6),
    "varnothing":         (0x2205, SY, 0xC6),
    # Logic (Symbol)
    "forall":             (0x2200, SY, 0x22),
    "exists":             (0x2203, SY, 0x24),
    "neg":                (0x00AC, SY, 0xD8),
    "lnot":               (0x00AC, SY, 0xD8),
    "wedge":              (0x2227, SY, 0xD9),
    "land":               (0x2227, SY, 0xD9),
    "vee":                (0x2228, SY, 0xDA),
    "lor":                (0x2228, SY, 0xDA),
    "therefore":          (0x2234, SY, 0x5C),
    # Mui ten (Symbol)
    "rightarrow":         (0x2192, SY, 0xAE),
    "to":                 (0x2192, SY, 0xAE),
    "longrightarrow":     (0x2192, SY, 0xAE),
    "leftarrow":          (0x2190, SY, 0xAC),
    "longleftarrow":      (0x2190, SY, 0xAC),
    "leftrightarrow":     (0x2194, SY, 0xAB),
    "longleftrightarrow": (0x2194, SY, 0xAB),
    "uparrow":            (0x2191, SY, 0xAD),
    "downarrow":          (0x2193, SY, 0xAF),
    "Rightarrow":         (0x21D2, SY, 0xDE),
    "implies":            (0x21D2, SY, 0xDE),
    "Longrightarrow":     (0x21D2, SY, 0xDE),
    "Leftarrow":          (0x21D0, SY, 0xDC),
    "Longleftarrow":      (0x21D0, SY, 0xDC),
    "Leftrightarrow":     (0x21D4, SY, 0xDB),
    "iff":                (0x21D4, SY, 0xDB),
    "Longleftrightarrow": (0x21D4, SY, 0xDB),
    "Uparrow":            (0x21D1, SY, 0xDD),
    "Downarrow":          (0x21D3, SY, 0xDF),
    # Ky hieu dac biet (Symbol)
    "Re":                 (0x211C, SY, 0xC2),
    "Im":                 (0x2111, SY, 0xC1),
    "aleph":              (0x2135, SY, 0xC0),
    "wp":                 (0x2118, SY, 0xC3),
    "prime":              (0x2032, SY, 0xA2),
    "diamond":            (0x25CA, SY, 0xE0),
    "Diamond":            (0x25CA, SY, 0xE0),
    "dots":               (0x2026, SY, 0xBC),
    "ldots":              (0x2026, SY, 0xBC),
    # --- MT Extra font (0x8B) - 100% da xac minh tren mtextra.ttf ---
    "parallel":           (0x2225, ME, 0x50),
    "mp":                 (0x2213, ME, 0x6D),
    "circ":               (0x2218, ME, 0x6F),
    "cdots":              (0x22EF, ME, 0x4C),
    "vdots":              (0x22EE, ME, 0x4D),
    "ddots":              (0x22F1, ME, 0x4F),
    "triangle":           (0x25B3, ME, 0x56),
    "measuredangle":      (0x2221, ME, 0x52),
    "sphericalangle":     (0x2222, ME, 0x53),
    "because":            (0x2235, ME, 0x51),
    "simeq":              (0x2243, ME, 0x3B),
    "ll":                 (0x226A, ME, 0x3D),
    "gg":                 (0x226B, ME, 0x3F),
    "doteq":              (0x2250, ME, 0x42),
    "odot":               (0x2299, ME, 0x65),
    "prec":               (0x227A, ME, 0x70),
    "succ":               (0x227B, ME, 0x66),
    "hbar":               (0x210F, ME, 0x68),
    "ell":                (0x2113, ME, 0x6C),
    "mapsto":             (0x21A6, ME, 0x61),
    "updownarrow":        (0x2195, ME, 0x62),
    "nearrow":            (0x2197, ME, 0x5A),
    "searrow":            (0x2198, ME, 0x5D),
    "rightleftharpoons":  (0x21CC, ME, 0x83),
    "rightharpoonup":     (0x21C0, ME, 0x86),
    "rightharpoondown":   (0x21C1, ME, 0x87),
    "square":             (0x25A1, ME, 0x57),
    "Box":                (0x25A1, ME, 0x57),
    "frown":              (0x2322, ME, 0x29),
    "smile":              (0x2323, ME, 0x28),
    # --- Unicode BMP (Text / font-link Windows) ---
    "setminus":           (0x2216, TX, None),
    "smallsetminus":      (0x2216, TX, None),
    "asymp":              (0x224D, TX, None),
    "star":               (0x22C6, TX, None),
    "top":                (0x22A4, TX, None),
    "vdash":              (0x22A2, TX, None),
    "models":             (0x22A8, TX, None),
    "blacksquare":        (0x25A0, TX, None),
}
SYMBOLS_OP = {k: v[0] for k, v in SYMBOLS_SPEC.items()}

# Toan tu lon (Big Operators) -> sinh TMPL chuan MathType 7
BIGOP_COMMANDS = {
    "int":       (SelectorType.tmINTEG,  0x0001 | 0x0100, None),
    "iint":      (SelectorType.tmINTEG,  0x0002 | 0x0100, None),
    "iiint":     (SelectorType.tmINTEG,  0x0003 | 0x0100, None),
    "oint":      (SelectorType.tmINTEG,  0x0005 | 0x0100, None),
    "sum":       (SelectorType.tmSUM,    0x0040, None),
    "prod":      (SelectorType.tmPROD,   0x0040, None),
    "coprod":    (SelectorType.tmCOPROD, 0x0040, None),
    "bigcup":    (SelectorType.tmUNION,  0x0040, None),
    "bigcap":    (SelectorType.tmINTER,  0x0040, None),
    "bigoplus":  (SelectorType.tmSUMOP,  0x0040, (0x2295, SY, 0xC5)),
    "bigotimes": (SelectorType.tmSUMOP,  0x0040, (0x2297, SY, 0xC4)),
    "bigvee":    (SelectorType.tmSUMOP,  0x0040, (0x2228, SY, 0xDA)),
    "bigwedge":  (SelectorType.tmSUMOP,  0x0040, (0x2227, SY, 0xD9)),
}

# Tap so net doi \mathbb -> dung truc tiep glyph MT Extra (Rbb..Nbb)
_MATHBB_MAP = {
    "R": (0x211D, ME, 0xA1),
    "Z": (0x2124, ME, 0xA2),
    "C": (0x2102, ME, 0xA3),
    "Q": (0x211A, ME, 0xA4),
    "N": (0x2115, ME, 0xA5),
}
# Chu thu phap \mathcal / Gothic \mathfrak -> BMP Letterlike / User style
_MATHCAL_MAP = {
    "B": 0x212C, "E": 0x2130, "F": 0x2131, "H": 0x210B,
    "I": 0x2110, "L": 0x2112, "M": 0x2133, "P": 0x2118, "R": 0x211B,
}
_MATHFRAK_MAP = {
    "C": 0x212D, "H": 0x210C, "I": 0x2111, "R": 0x211C, "Z": 0x2128,
}

_COLOR_RGB = {
    "red": (200, 0, 0), "blue": (0, 70, 200), "green": (0, 140, 60),
    "black": (0, 0, 0), "orange": (220, 110, 0), "purple": (130, 0, 160),
    "gray": (110, 110, 110), "grey": (110, 110, 110), "brown": (140, 70, 20),
    "cyan": (0, 150, 180), "magenta": (190, 0, 140), "navy": (0, 40, 120),
}

# Ky tu don trong math -> ky hieu SYMBOL voi char8
_MATH_CHAR = {
    "-": (0x2212, SY, 0x2D),     # MINUS SIGN
    "+": (0x002B, SY, 0x2B),
    "=": (0x003D, SY, 0x3D),
    "<": (0x003C, SY, 0x3C),
    ">": (0x003E, SY, 0x3E),
    "\u00b0": (0x00B0, SY, 0xB0),  # do (degree)
    "≤": (0x2264, SY, 0xA3),
    "≥": (0x2265, SY, 0xB3),
    "≠": (0x2260, SY, 0xB9),
}


class _Tok:
    def __init__(self, s):
        self.s = s
        self.i = 0
        self.color_next_idx = 1

    def eof(self):
        return self.i >= len(self.s)

    def peek(self):
        return None if self.eof() else self.s[self.i]

    def next(self):
        c = self.s[self.i]
        self.i += 1
        return c

    def command(self):
        if self.eof():
            return ""
        if not self.s[self.i].isalpha():
            return self.next()
        j = self.i
        while not self.eof() and self.s[self.i].isalpha():
            self.i += 1
        return self.s[j:self.i]


def _skip_ws(t):
    while not t.eof() and t.peek() in (" ", "\t", "\n", "\r"):
        t.next()


def _cmd_nodes(name):
    if name in FUNCTION_COMMANDS:
        return function_text(name)
    if name in SYMBOLS_LC:
        mc, b8 = SYMBOLS_LC[name]
        return [Char(mc, LC, bits8=b8)]
    if name in SYMBOLS_UC_FULL:
        mc, b8 = SYMBOLS_UC_FULL[name]
        return [Char(mc, UC, bits8=b8)]
    if name in SYMBOLS_SPEC:
        mc, tf, b8 = SYMBOLS_SPEC[name]
        return [Char(mc, tf, bits8=b8)]
    if name == "nmid":
        return [embell_char(Char(0x007C, SY, bits8=0x7C), EmbellType.embNOT)]
    if name == "nexists":
        return [embell_char(Char(0x2203, SY, bits8=0x24), EmbellType.embNOT)]
    if name in SPACE_COMMANDS:
        cnt = SPACE_COMMANDS[name]
        return [Char(0x0020, TX) for _ in range(cnt)]
    if name in IGNORE_COMMANDS or name in SIZE_DELIM_COMMANDS:
        return []
    if name in ESCAPED_CHARS:
        return [text_char(ESCAPED_CHARS[name])]
    return None


def _retag(nodes, typeface, function=False):
    """Doi style cac ky tu Latin trong mot group; giu nguyen symbol/Greek/MTExtra."""
    first = True

    def visit(node):
        nonlocal first
        if node.tag == RecordType.CHAR:
            c = node.value
            if typeface == VEC and c.typeface in (LC, UC):
                # \boldsymbol{\alpha} -> giu ky tu Hy Lap, dung kieu in dam neu can
                pass
            elif c.typeface not in (SY, LC, UC, ME):
                c.typeface = NUM if chr(c.mtcode).isdigit() and typeface == TX else typeface
                if function and first:
                    c.options |= OptionType.MtefOptCharFuncStart
                    first = False
        for child in getattr(node, "children", []):
            visit(child)

    for node in nodes:
        visit(node)
    return nodes


def _read_delimiter(t, default="("):
    """Doc dau phan cach sau \\left hoac \\right."""
    _skip_ws(t)
    if t.eof():
        return default
    if t.peek() != "\\":
        return t.next()
    t.next()
    name = t.command()
    return {
        "lbrace": "{", "rbrace": "}", "{": "{", "}": "}",
        "lvert": "|", "rvert": "|", "vert": "|",
        "|": "||", "Vert": "||", "lVert": "||", "rVert": "||",
        "lfloor": "lfloor", "rfloor": "rfloor",
        "lceil": "lceil", "rceil": "rceil",
        "langle": "langle", "rangle": "rangle",
        ".": ".",
    }.get(name, default)


def _read_braced_text(t):
    """Doc noi dung trong mot cap { } va ho tro ngoac long nhau."""
    _skip_ws(t)
    if t.peek() != "{":
        return ""
    t.next()
    depth = 1
    out = []
    while not t.eof() and depth:
        c = t.next()
        if c == "{":
            depth += 1
            if depth > 1:
                out.append(c)
        elif c == "}":
            depth -= 1
            if depth:
                out.append(c)
        else:
            out.append(c)
    return "".join(out)


def _read_optional_bracket(t):
    """Doc tuy chon [...] neu co, tra ve noi dung ben trong hoac None."""
    _skip_ws(t)
    if t.peek() != "[":
        return None
    t.next()
    depth = 1
    out = []
    while not t.eof() and depth:
        c = t.next()
        if c == "[":
            depth += 1
            out.append(c)
        elif c == "]":
            depth -= 1
            if depth:
                out.append(c)
        else:
            out.append(c)
    return "".join(out)


def _extract_environment(t, raw_env):
    """Lay noi dung den \\end{raw_env} (giu dung hoa/thuong, ho tro long nhau)."""
    begin_marker = r"\begin{" + raw_env + "}"
    end_marker = r"\end{" + raw_env + "}"
    depth = 1
    pos = t.i
    while pos < len(t.s):
        nb = t.s.find(begin_marker, pos)
        ne = t.s.find(end_marker, pos)
        if ne < 0:
            body = t.s[t.i:]
            t.i = len(t.s)
            return body
        if nb >= 0 and nb < ne:
            depth += 1
            pos = nb + len(begin_marker)
        else:
            depth -= 1
            if depth == 0:
                body = t.s[t.i:ne]
                t.i = ne + len(end_marker)
                return body
            pos = ne + len(end_marker)
    body = t.s[t.i:]
    t.i = len(t.s)
    return body


def _split_top_level(text, separator="\\\\"):
    """Tach theo separator chi khi dang o ngoai nhom { } va moi truong \\begin..\\end."""
    parts, current = [], []
    depth = 0
    env_depth = 0
    i = 0
    while i < len(text):
        if text.startswith(r"\begin{", i):
            env_depth += 1
        elif text.startswith(r"\end{", i) and env_depth > 0:
            env_depth -= 1
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}" and depth:
            depth -= 1
        if depth == 0 and env_depth == 0 and text.startswith(separator, i):
            parts.append("".join(current).strip())
            current = []
            i += len(separator)
            if separator == r"\\" and i < len(text) and text[i] == "[":
                close = text.find("]", i + 1)
                if close >= 0:
                    i = close + 1
            continue
        current.append(c)
        i += 1
    parts.append("".join(current).strip())
    return parts


def _pile(rows, halign=0, valign=1):
    pile = MtPile()
    pile.halign = halign
    pile.valign = valign
    return MtAST(RecordType.PILE, pile, [Line(row) for row in rows])


def _parse_array_col_spec(spec: str):
    """Phan tich chuoi dinh dang cot cua array, vd '{c|c}' -> (ncols, col_parts_bytes)."""
    spec = spec.strip()
    if spec.startswith("{") and spec.endswith("}"):
        spec = spec[1:-1]
    # Moi '|' nam giua cac cot tao vach ke doc (1=solid)
    bars = [0]
    for ch in spec:
        if ch == "|":
            bars[-1] = 1
        elif ch in "lcrp":
            bars.append(0)
    if len(bars) <= 1:
        return None
    return pack_parts(bars)


def _parse_environment(raw_env, body):
    """Tao MTEF MATRIX/PILE/FENCE chuan cho tat ca moi truong nhieu dong & ma tran."""
    col_parts = None
    if raw_env == "array":
        m = re.match(r"^\s*(\{[^{}]*\})\s*", body)
        if m:
            col_parts = _parse_array_col_spec(m.group(1))
            body = body[m.end():]

    raw_rows = _split_top_level(body, r"\\")
    # Xu ly \hline giua cac hang de tao row_parts
    cleaned_rows = []
    hline_before = []
    pending_hline = False
    for r in raw_rows:
        r_s = r.strip()
        if not r_s:
            continue
        if r_s.startswith(r"\hline"):
            pending_hline = True
            r_s = re.sub(r"^\\hline\s*", "", r_s).strip()
            if not r_s:
                continue
        trail_hline = False
        if r_s.endswith(r"\hline"):
            trail_hline = True
            r_s = re.sub(r"\\hline\s*$", "", r_s).strip()
        cleaned_rows.append(r_s)
        hline_before.append(1 if pending_hline else 0)
        pending_hline = trail_hline
    hline_before.append(1 if pending_hline else 0)

    if not cleaned_rows:
        cleaned_rows = [""]
        hline_before = [0, 0]

    row_parts = pack_parts(hline_before) if any(hline_before) else None

    # Tach cot theo '&' o muc ngoai cung
    grid = []
    max_cols = 1
    for r in cleaned_rows:
        cells = _split_top_level(r, "&")
        max_cols = max(max_cols, len(cells))
        grid.append([_parse_seq(_Tok(cell)) for cell in cells])

    env_low = raw_env.rstrip("*").lower()

    # He/matrix co >= 2 cot hoac la moi truong ma tran -> dung MATRIX (0x05) chuan!
    if raw_env == "cases":
        mat = matrix(grid, valign=1, h_just=1, v_just=1)  # can trai 2 cot
        return fenced([mat], left=True, right=False, kind=SelectorType.tmBRACE)

    if raw_env in ("matrix", "smallmatrix", "pmatrix", "bmatrix", "vmatrix", "Vmatrix", "Bmatrix"):
        mat = matrix(grid, valign=1, h_just=2, v_just=1, row_parts=row_parts, col_parts=col_parts)
        fence_kind = {
            "pmatrix": SelectorType.tmPAREN,
            "bmatrix": SelectorType.tmBRACK,
            "vmatrix": SelectorType.tmBAR,
            "Vmatrix": SelectorType.tmDBAR,
            "Bmatrix": SelectorType.tmBRACE,
        }.get(raw_env)
        if fence_kind is not None:
            return fenced([mat], left=True, right=True, kind=fence_kind)
        return mat

    if raw_env == "array":
        if max_cols >= 2 or row_parts or col_parts:
            return matrix(grid, valign=1, h_just=2, v_just=1, row_parts=row_parts, col_parts=col_parts)
        return _pile([row[0] for row in grid], halign=0, valign=1)

    # aligned / align / alignedat / split / gather
    if max_cols >= 2 and env_low in ("aligned", "align", "alignedat", "split"):
        # Ghep cac cot bang MATRIX can trai/phai hoac PILE neu la 'x &= 1'
        return matrix(grid, valign=1, h_just=1, v_just=1)
    flat_rows = [[n for cell in row for n in cell] for row in grid]
    return _pile(flat_rows, halign=0, valign=1)


def _parse_text_literal(text):
    """Parse chuoi ben trong \\text{...} / \\textrm{...} / \\mbox{...}, GIU NGUYEN KHOANG TRANG."""
    nodes = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == " ":
            nodes.append(Char(0x0020, TX))
            i += 1
        elif c == "\\":
            t2 = _Tok(text[i + 1:])
            cmd = t2.command()
            i += 1 + t2.i
            res = _cmd_nodes(cmd)
            if res:
                nodes.extend(res)
        elif c.isdigit():
            nodes.append(Char(ord(c), NUM))
            i += 1
        else:
            nodes.append(Char(ord(c), TX))
            i += 1
    return nodes


def _make_fence_from_pair(inner, left_d, right_d):
    """Tao node TMPL dung chuan MTEF 5 cho moi cap \\left <L> ... \\right <R>."""
    kind_map = {
        "(": SelectorType.tmPAREN, ")": SelectorType.tmPAREN,
        "[": SelectorType.tmBRACK, "]": SelectorType.tmBRACK,
        "{": SelectorType.tmBRACE, "}": SelectorType.tmBRACE,
        "|": SelectorType.tmBAR,
        "||": SelectorType.tmDBAR,
        "lfloor": SelectorType.tmFLOOR, "rfloor": SelectorType.tmFLOOR,
        "lceil": SelectorType.tmCEILING, "rceil": SelectorType.tmCEILING,
        "langle": SelectorType.tmANGLE, "rangle": SelectorType.tmANGLE,
    }
    # 1. Ngoac 1 ben: \left\{...\right. hoac \left....\right|
    if left_d != "." and right_d == ".":
        return fenced(inner, left=True, right=False, kind=kind_map.get(left_d, SelectorType.tmPAREN))
    if left_d == "." and right_d != ".":
        return fenced(inner, left=False, right=True, kind=kind_map.get(right_d, SelectorType.tmBAR))
    if left_d == "." and right_d == ".":
        return inner  # khong co ngoac

    # 2. Cap chuan khop nhau
    matched = {
        ("(", ")"): SelectorType.tmPAREN,
        ("[", "]"): SelectorType.tmBRACK,
        ("{", "}"): SelectorType.tmBRACE,
        ("|", "|"): SelectorType.tmBAR,
        ("||", "||"): SelectorType.tmDBAR,
        ("lfloor", "rfloor"): SelectorType.tmFLOOR,
        ("lceil", "rceil"): SelectorType.tmCEILING,
        ("langle", "rangle"): SelectorType.tmANGLE,
    }
    if (left_d, right_d) in matched:
        return fenced(inner, left=True, right=True, kind=matched[(left_d, right_d)])

    # 3. Nua khoang / khoang khac ngoac hai ben: [a;b), (a;b], ]a;b[
    if left_d in ("(", ")", "[", "]") and right_d in ("(", ")", "[", "]"):
        return interval(inner, left_d, right_d)

    # Fallback an toan
    return fenced(inner, left=True, right=True, kind=kind_map.get(left_d, SelectorType.tmPAREN))


def _find_matching_cmd(s, start, open_cmds, close_cmds):
    """Tim lenh dong tuong ung (ho tro long nhau), tra ve (pos, close_cmd) hoac (-1, '')."""
    depth = 1
    i = start
    while i < len(s):
        if s[i] == "\\":
            j = i + 1
            if j < len(s):
                if s[j].isalpha():
                    k = j
                    while k < len(s) and s[k].isalpha():
                        k += 1
                    cmd = s[j:k]
                else:
                    cmd = s[j]
                    k = j + 1
                if cmd in close_cmds:
                    depth -= 1
                    if depth == 0:
                        return i, "\\" + cmd
                elif cmd in open_cmds:
                    depth += 1
                i = k
                continue
        i += 1
    return -1, ""


def _find_matching_bar(s, start):
    """Tim dau '|' dong tuong ung, ho tro long nhau nhu ||x| - 1|."""
    # Quy tac nhan dien '|' mo long nhau: '|' dung ngay sau '|' mo, '(', '[', '{',
    # hoac sau toan tu (+, -, =, <, >, ,, ;) la mo moi; con lai la dong.
    depth = 1
    brace_depth = 0
    i = start
    prev_sig = "|"  # ngay truoc vi tri start la '|' mo
    while i < len(s):
        c = s[i]
        if c == "\\":
            j = i + 1
            if j < len(s):
                if s[j].isalpha():
                    while j < len(s) and s[j].isalpha():
                        j += 1
                else:
                    j += 1
                tok = s[i:j]
                if tok in (r"\left", r"\right"):
                    i = j
                    continue
                prev_sig = "A"
                i = j
                continue
        if c == "{":
            brace_depth += 1
            prev_sig = "{"
        elif c == "}" and brace_depth > 0:
            brace_depth -= 1
            prev_sig = "}"
        elif c == "|" and brace_depth == 0:
            if prev_sig in ("|", "(", "[", "{", "+", "-", "=", "<", ">", ",", ";"):
                depth += 1
                prev_sig = "|"
            else:
                depth -= 1
                if depth == 0:
                    return i
                prev_sig = "A"
        elif not c.isspace():
            prev_sig = c
        i += 1
    return -1


def _find_bare_interval_or_fence(s, start, open_ch):
    """Tim dau ngoac dong cho ( hoac [ (hoac ] mo khoang kieu Phap ]a;b[).
    Ho tro ca nua khoang khong dung \\left/\\right nhu [0; 1), (2; 5], ]0; 1[.
    Tra ve (close_pos, close_ch) hoac (-1, '').
    """
    match_ch = {"(": ")", "[": "]"}.get(open_ch, "")
    other_close = {"(": "]", "[": ")"}.get(open_ch, "")
    if open_ch == "]":
        # Khoang mo kieu Phap ]a; b[
        depth_b = 0
        i = start
        has_sep = False
        while i < len(s):
            c = s[i]
            if c == "\\":
                i += 2
                continue
            if c == "{": depth_b += 1
            elif c == "}" and depth_b: depth_b -= 1
            elif depth_b == 0:
                if c in (";", ","):
                    has_sep = True
                elif c == "[" and has_sep:
                    return i, "["
                elif c in ("]", ")", "="):
                    return -1, ""
            i += 1
        return -1, ""

    # Scan voi stack ngoac don gian de phan biet [0; 1) voi [a + (b+c)]
    brace_d = 0
    inner_p = 0
    inner_b = 0
    has_sep = False
    i = start
    while i < len(s):
        c = s[i]
        if c == "\\":
            j = i + 1
            if j < len(s) and s[j].isalpha():
                while j < len(s) and s[j].isalpha():
                    j += 1
            else:
                j += 1
            i = j
            continue
        if c == "{":
            brace_d += 1
        elif c == "}" and brace_d > 0:
            brace_d -= 1
        elif brace_d == 0:
            if c == "(":
                inner_p += 1
            elif c == "[":
                inner_b += 1
            elif c == ")":
                if inner_p > 0:
                    inner_p -= 1
                elif inner_b == 0:
                    if open_ch == "(":
                        return i, ")"
                    if open_ch == "[" and has_sep:
                        return i, ")"
                    return -1, ""
            elif c == "]":
                if inner_b > 0:
                    inner_b -= 1
                elif inner_p == 0:
                    if open_ch == "[":
                        return i, "]"
                    if open_ch == "(" and has_sep:
                        return i, "]"
                    return -1, ""
            elif c in (";", ",") and inner_p == 0 and inner_b == 0:
                has_sep = True
        i += 1
    return -1, ""


def _parse_group(t):
    """Doc mot 'atom-group': { ... } -> list node, hoac mot atom don."""
    _skip_ws(t)
    if t.peek() == "{":
        content = _read_braced_text(t)
        # Ho tro cu phap cu {n \choose k}
        parts = _split_top_level(content, r"\choose")
        if len(parts) == 2:
            top_n = _parse_seq(_Tok(parts[0]))
            bot_n = _parse_seq(_Tok(parts[1]))
            return [fenced([_pile([top_n, bot_n], halign=1, valign=1)], kind=SelectorType.tmPAREN)]
        return _parse_seq(_Tok(content))
    a = _parse_atom(t)
    return a if a is not None else []


def _apply_dot_embell(nodes, embell_type):
    if len(nodes) == 1 and nodes[0].tag == RecordType.CHAR:
        return [embell_char(nodes[0], embell_type)]
    dot_ch = {
        EmbellType.emb1DOT: 0x02D9,
        EmbellType.emb2DOT: 0x00A8,
        EmbellType.emb3DOT: 0x20DB,
    }.get(embell_type, 0x02D9)
    return [lim_tmpl(nodes, upper=[Char(dot_ch, TX)])]


def _parse_atom(t):
    """Mot atom: tra ve list node (thuong 1)."""
    _skip_ws(t)
    c = t.peek()
    if c is None:
        return []
    if c == "\\":
        t.next()
        name = t.command()

        # 1. Moi truong \begin{...} ... \end{...}
        if name == "begin":
            raw_env = _read_braced_text(t).strip()
            env_low = raw_env.rstrip("*").lower()
            supported = {
                "cases", "aligned", "alignedat", "align", "gather", "split",
                "array", "matrix", "smallmatrix", "pmatrix", "bmatrix",
                "vmatrix", "vmatrix", "bmatrix",
            }
            if env_low in supported or raw_env in ("Vmatrix", "Bmatrix"):
                body = _extract_environment(t, raw_env)
                return [_parse_environment(raw_env, body)]
            return []

        # 2. Phan so & To hop & Substack & Prescript
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            num = _parse_group(t)
            den = _parse_group(t)
            return [frac(num, den)]
        if name in ("binom", "dbinom", "tbinom"):
            top_n = _parse_group(t)
            bot_n = _parse_group(t)
            return [fenced([_pile([top_n, bot_n], halign=1, valign=1)], kind=SelectorType.tmPAREN)]
        if name == "substack":
            raw = _read_braced_text(t)
            rows = [_parse_seq(_Tok(r)) for r in _split_top_level(raw, r"\\") if r.strip()]
            return [_pile(rows or [[]], halign=1, valign=1)]
        if name == "prescript":
            sup_n = _parse_group(t)
            sub_n = _parse_group(t)
            base_n = _parse_group(t)
            return [subsup(sub_n, sup_n)] + base_n

        # 3. Can thuc
        if name == "sqrt":
            _skip_ws(t)
            if t.peek() == "[":
                idx_s = _read_optional_bracket(t)
                idx = _parse_seq(_Tok(idx_s or ""))
                rad = _parse_group(t)
                return [nth_root(rad, idx)]
            rad = _parse_group(t)
            return [sqrt(rad)]

        # 4. Dau phu tren/duoi dau: vector, cung tron, mu, nga, gach, cham, ngoac om, xep chong, mui ten
        if name in ("vec", "overrightarrow"):
            return [vec(_parse_group(t), direction="right")]
        if name == "overleftarrow":
            return [vec(_parse_group(t), direction="left")]
        if name == "overleftrightarrow":
            return [vec(_parse_group(t), direction="both")]
        if name == "underrightarrow":
            return [vec(_parse_group(t), direction="right", under=True)]
        if name in ("overparen", "wideparen", "overarc"):
            return [arc(_parse_group(t))]
        if name in ("widehat", "hat"):
            return [hat(_parse_group(t))]
        if name in ("widetilde", "tilde"):
            return [tilde(_parse_group(t))]
        if name in ("overline", "bar"):
            return [overbar(_parse_group(t))]
        if name == "underline":
            return [underbar(_parse_group(t))]
        if name == "dot":
            return _apply_dot_embell(_parse_group(t), EmbellType.emb1DOT)
        if name == "ddot":
            return _apply_dot_embell(_parse_group(t), EmbellType.emb2DOT)
        if name == "dddot":
            return _apply_dot_embell(_parse_group(t), EmbellType.emb3DOT)
        if name in ("acute", "grave", "check", "breve", "mathring"):
            acc_map = {
                "acute": 0x00B4, "grave": 0x0060, "check": 0x02C7,
                "breve": 0x02D8, "mathring": 0x02DA,
            }
            content = _parse_group(t)
            return [lim_tmpl(content, upper=[Char(acc_map[name], TX)])]
        if name in ("overbrace", "underbrace", "overbracket", "underbracket"):
            body = _parse_group(t)
            is_top = name.startswith("over")
            label = None
            _skip_ws(t)
            if is_top and t.peek() == "^":
                t.next()
                label = _parse_group(t)
            elif (not is_top) and t.peek() == "_":
                t.next()
                label = _parse_group(t)
            if "brace" in name:
                return [hbrace(body, label=label, top=is_top)]
            return [hbrack(body, label=label, top=is_top)]
        if name in ("overset", "stackrel"):
            _skip_ws(t)
            top_raw = _read_braced_text(t) if t.peek() == "{" else ""
            if not top_raw:
                top_nodes = _parse_group(t)
            else:
                top_nodes = None
            base_nodes = _parse_group(t)
            # Nhan dien dac biet cung tron: \overset{\frown}{AB} -> tmARC chuan!
            if top_raw.strip() == r"\frown":
                return [arc(base_nodes)]
            if top_nodes is None:
                top_nodes = _parse_seq(_Tok(top_raw))
            return [lim_tmpl(base_nodes, upper=top_nodes)]
        if name == "underset":
            bot_nodes = _parse_group(t)
            base_nodes = _parse_group(t)
            return [lim_tmpl(base_nodes, lower=bot_nodes)]
        if name in ("xrightarrow", "xleftarrow", "xleftrightarrow"):
            bot_raw = _read_optional_bracket(t)
            top_nodes = _parse_group(t)
            bot_nodes = _parse_seq(_Tok(bot_raw)) if bot_raw is not None else None
            direction = {"xrightarrow": "right", "xleftarrow": "left", "xleftrightarrow": "both"}[name]
            return [arrow_tmpl(direction=direction, top=top_nodes, bottom=bot_nodes)]
        if name in ("xrightleftharpoons", "xleftrightharpoons"):
            bot_raw = _read_optional_bracket(t)
            top_nodes = _parse_group(t)
            bot_nodes = _parse_seq(_Tok(bot_raw)) if bot_raw is not None else None
            arr_char = Char(0x21CC, ME, bits8=0x83) if name == "xrightleftharpoons" else Char(0x21CB, ME, bits8=0x82)
            has_top = bool(top_nodes)
            has_bot = bool(bot_nodes)
            if has_top or has_bot:
                return [lim_tmpl([arr_char], lower=bot_nodes if has_bot else None, upper=top_nodes if has_top else None)]
            return [arr_char]
        if name in ("cancel", "bcancel", "xcancel"):
            v = {"cancel": 0x02, "bcancel": 0x04, "xcancel": 0x06}[name]
            return [strike(_parse_group(t), var=v)]
        if name == "boxed":
            return [boxed(_parse_group(t))]

        # 5. Phu dinh \not=, \not\in, \not\subset, ...
        if name == "not":
            _skip_ws(t)
            if t.peek() == "=":
                t.next()
                return [Char(0x2260, SY, bits8=0xB9)]
            if t.peek() == "\\":
                save = t.i
                t.next()
                nxt = t.command()
                if nxt == "in":
                    return [Char(0x2209, SY, bits8=0xCF)]
                if nxt == "subset":
                    return [Char(0x2284, SY, bits8=0xCB)]
                if nxt == "equiv":
                    return [embell_char(Char(0x2261, SY, bits8=0xBA), EmbellType.embNOT)]
                t.i = save
            nxt_nodes = _parse_atom(t)
            if len(nxt_nodes) == 1 and nxt_nodes[0].tag == RecordType.CHAR:
                return [embell_char(nxt_nodes[0], EmbellType.embNOT)]
            return nxt_nodes

        # 6. Kieu chu, Tap so \mathbb, \mathcal, \mathfrak, \text, \color, \pmod, \bmod
        if name in ("text", "textrm", "mbox"):
            _skip_ws(t)
            if t.peek() == "{":
                return _parse_text_literal(_read_braced_text(t))
            return _retag(_parse_group(t), TX)
        if name == "mathbb":
            raw = _read_braced_text(t) if (t.peek() == "{" or (_skip_ws(t) or t.peek() == "{")) else ""
            if raw:
                out = []
                for ch in raw:
                    if ch in _MATHBB_MAP:
                        mc, tf, b8 = _MATHBB_MAP[ch]
                        out.append(Char(mc, tf, bits8=b8))
                    elif not ch.isspace():
                        out.append(Char(ord(ch), VEC))
                return out
            return _retag(_parse_group(t), VEC)
        if name == "mathcal":
            _skip_ws(t)
            if t.peek() == "{":
                raw = _read_braced_text(t)
                out = []
                for ch in raw:
                    if ch in _MATHCAL_MAP:
                        out.append(Char(_MATHCAL_MAP[ch], TX))
                    elif not ch.isspace():
                        out.append(Char(ord(ch), CharTypeface.fnUSER2))
                return out
            return _retag(_parse_group(t), CharTypeface.fnUSER2)
        if name == "mathfrak":
            _skip_ws(t)
            if t.peek() == "{":
                raw = _read_braced_text(t)
                out = []
                for ch in raw:
                    if ch in _MATHFRAK_MAP:
                        out.append(Char(_MATHFRAK_MAP[ch], TX))
                    elif not ch.isspace():
                        out.append(Char(ord(ch), CharTypeface.fnUSER1))
                return out
            return _retag(_parse_group(t), CharTypeface.fnUSER1)
        if name == "color":
            cname = _read_braced_text(t).strip().lower()
            content = _parse_group(t)
            rgb = _COLOR_RGB.get(cname)
            if rgb and content:
                c1 = t.color_next_idx
                c2 = c1 + 1
                t.color_next_idx += 2
                return ([color_def(*rgb, name=cname), color_ref(c1)]
                        + content
                        + [color_def(0, 0, 0, name="black"), color_ref(c2)])
            return content
        if name == "pmod":
            mod_arg = _parse_group(t)
            return [
                Char(0x0020, TX),
                fenced(function_text("mod") + [Char(0x0020, TX)] + mod_arg, kind=SelectorType.tmPAREN),
            ]
        if name == "bmod":
            return [Char(0x0020, TX)] + function_text("mod") + [Char(0x0020, TX)]
        if name == "operatorname":
            if t.peek() == "*":
                t.next()
            return _retag(_parse_group(t), FN, function=True)
        if name in STYLE_COMMANDS:
            return _retag(_parse_group(t), STYLE_COMMANDS[name])

        # 7. Ngoac co gian \left ... \right
        if name == "left":
            left_d = _read_delimiter(t, "(")
            inner = _parse_seq(t, stop_cmd="right")
            right_d = ")"
            if t.peek() == "\\":
                t.next()
                t.command()  # 'right'
                right_d = _read_delimiter(t, ")")
            res = _make_fence_from_pair(inner, left_d, right_d)
            return res if isinstance(res, list) else [res]
        if name == "right":
            _read_delimiter(t, ")")
            return []

        # 8. Cac ngoac cap khong dung \left...\right: \|...\|, \lVert...\rVert, \lvert...\rvert, \lfloor...\rfloor, \lceil...\rceil, \langle...\rangle
        if name in ("|", "lVert", "Vert"):
            pos, mark = _find_matching_cmd(t.s, t.i, {name}, {"|", "rVert", "Vert"})
            if pos >= 0:
                body = t.s[t.i:pos]
                t.i = pos + len(mark)
                return [fenced(_parse_seq(_Tok(body)), kind=SelectorType.tmDBAR)]
            return [Char(0x2016, ME)]
        if name == "rVert":
            return [Char(0x2016, ME)]
        if name in ("lvert", "vert"):
            pos, mark = _find_matching_cmd(t.s, t.i, {name}, {"rvert", "vert"})
            if pos >= 0:
                body = t.s[t.i:pos]
                t.i = pos + len(mark)
                return [fenced(_parse_seq(_Tok(body)), kind=SelectorType.tmBAR)]
            return [Char(0x007C, SY, bits8=0x7C)]
        if name == "rvert":
            return [Char(0x007C, SY, bits8=0x7C)]
        if name == "lfloor":
            pos, mark = _find_matching_cmd(t.s, t.i, {"lfloor"}, {"rfloor"})
            if pos >= 0:
                body = t.s[t.i:pos]
                t.i = pos + len(mark)
                return [fenced(_parse_seq(_Tok(body)), kind=SelectorType.tmFLOOR)]
            return [Char(0x230A, TX)]
        if name == "lceil":
            pos, mark = _find_matching_cmd(t.s, t.i, {"lceil"}, {"rceil"})
            if pos >= 0:
                body = t.s[t.i:pos]
                t.i = pos + len(mark)
                return [fenced(_parse_seq(_Tok(body)), kind=SelectorType.tmCEILING)]
            return [Char(0x2308, TX)]
        if name == "langle":
            pos, mark = _find_matching_cmd(t.s, t.i, {"langle"}, {"rangle"})
            if pos >= 0:
                body = t.s[t.i:pos]
                t.i = pos + len(mark)
                return [fenced(_parse_seq(_Tok(body)), kind=SelectorType.tmANGLE)]
            return [Char(0x2329, TX)]

        # 9. Toan tu lon (se duoc ghep can _/^ trong _parse_seq, tra ve sentinel tuple)
        if name in BIGOP_COMMANDS:
            return [("__BIGOP__", name)]
        if name in LIMIT_COMMANDS:
            return [("__LIMOP__", name)]

        # 10. Ky hieu & ham thuong
        nodes = _cmd_nodes(name)
        return nodes if nodes is not None else []

    if c == "{":
        content = _read_braced_text(t)
        parts = _split_top_level(content, r"\choose")
        if len(parts) == 2:
            top_n = _parse_seq(_Tok(parts[0]))
            bot_n = _parse_seq(_Tok(parts[1]))
            return [fenced([_pile([top_n, bot_n], halign=1, valign=1)], kind=SelectorType.tmPAREN)]
        return _parse_seq(_Tok(content))

    if c == "|":
        # Gia tri tuyet doi |...| co ho tro long nhau (vd ||x| - 1|)
        t.next()
        end = _find_matching_bar(t.s, t.i)
        if end >= 0:
            body = t.s[t.i:end]
            t.i = end + 1
            return [fenced(_parse_seq(_Tok(body)), kind=SelectorType.tmBAR)]
        return [Char(0x007C, SY, bits8=0x7C)]

    if c in "([]":
        pos, close_ch = _find_bare_interval_or_fence(t.s, t.i + 1, c)
        if pos >= 0:
            body = t.s[t.i + 1:pos]
            t.i = pos + 1
            inner = _parse_seq(_Tok(body))
            if (c, close_ch) == ("(", ")"):
                return [fenced(inner, kind=SelectorType.tmPAREN)]
            if (c, close_ch) == ("[", "]"):
                return [fenced(inner, kind=SelectorType.tmBRACK)]
            # Nua khoang [a;b), (a;b], ]a;b[ -> tmINTERVAL chuan!
            return [interval(inner, c, close_ch)]
        if c in "([":
            t.next()
            close = {"(": ")", "[": "]"}[c]
            inner = _parse_seq(t, stop=close)
            if t.peek() == close:
                t.next()
            kind = {"(": SelectorType.tmPAREN, "[": SelectorType.tmBRACK}[c]
            return [fenced(inner, kind=kind)]

    # Dau phay dao ham ' -> Symbol prime U+2032 (0xA2), '' -> U+2033 (0xB2)
    if c == "'":
        cnt = 0
        while t.peek() == "'":
            t.next()
            cnt += 1
        out = []
        while cnt >= 2:
            out.append(Char(0x2033, SY, bits8=0xB2))
            cnt -= 2
        if cnt == 1:
            out.append(Char(0x2032, SY, bits8=0xA2))
        return out

    # Ky tu don
    t.next()
    if c in _MATH_CHAR:
        code, tf, bits8 = _MATH_CHAR[c]
        return [Char(code, tf, bits8=bits8)]
    return [text_char(c)]


def _parse_seq(t, stop=None, stop_cmd=None):
    nodes = []
    while True:
        _skip_ws(t)
        c = t.peek()
        if c is None:
            break
        if stop and c == stop:
            break
        if stop_cmd and c == "\\":
            save = t.i
            t.next()
            nm = t.command()
            if nm == stop_cmd:
                t.i = save
                break
            t.i = save
        atom = _parse_atom(t)

        # Doc cac chi so ^ va _ (ho tro \limits / \nolimits chen giua)
        sub_n = sup_n = None
        while True:
            _skip_ws(t)
            ch = t.peek()
            if ch == "\\":
                save = t.i
                t.next()
                nm = t.command()
                if nm in ("limits", "nolimits"):
                    continue
                t.i = save
                break
            if ch == "^":
                t.next()
                sup_n = _parse_group(t)
            elif ch == "_":
                t.next()
                sub_n = _parse_group(t)
            else:
                break

        # Xu ly Toan tu lon -> sinh TMPL chuan (tmINTEG, tmSUM, tmPROD, tmUNION, tmINTER, tmSUMOP)
        if len(atom) == 1 and isinstance(atom[0], tuple) and atom[0][0] == "__BIGOP__":
            bname = atom[0][1]
            sel, base_var, custom_op = BIGOP_COMMANDS[bname]
            var = base_var
            if sub_n is not None:
                var |= 0x0010  # tvBO_LOWER
            if sup_n is not None:
                var |= 0x0020  # tvBO_UPPER
            op_node = Char(custom_op[0], custom_op[1], bits8=custom_op[2]) if custom_op else None
            nodes.append(bigop(sel, lower=sub_n, upper=sup_n, body=[], variation=var, op_char=op_node))
            continue

        # Xu ly Toan tu gioi han (\lim, \max, \min, \sup, \inf) -> tmLIM neu co can _/^
        if len(atom) == 1 and isinstance(atom[0], tuple) and atom[0][0] == "__LIMOP__":
            lname = atom[0][1]
            fn_nodes = function_text(lname)
            if sub_n is not None or sup_n is not None:
                nodes.append(lim_tmpl(fn_nodes, lower=sub_n, upper=sup_n))
            else:
                nodes.extend(fn_nodes)
            continue

        nodes.extend(atom)
        if sub_n is not None and sup_n is not None:
            nodes.append(subsup(sub_n, sup_n))
        elif sup_n is not None:
            nodes.append(sup(sup_n))
        elif sub_n is not None:
            nodes.append(sub(sub_n))
    return nodes


_DEG_RE = re.compile(r"\^\s*\{?\s*\\circ\s*\}?")


def latex_to_ast(latex):
    """Chuoi LaTeX (khong gom dau $) -> cay MtAST hoan chinh."""
    latex = normalize_latex_common(latex or "")
    # Chuan hoa cac bien the quan he do OCR/Gemini thuong tra ve.
    latex = latex.replace("≤", r"\le ").replace("≥", r"\ge ").replace("≠", r"\ne ")
    latex = re.sub(r"(?<![<\\])<\s*=", r"\\le ", latex)
    latex = re.sub(r"(?<![>\\])>\s*=", r"\\ge ", latex)
    latex = latex.replace(r"\leqslant", r"\leq").replace(r"\geqslant", r"\geq")
    # OCR co the tra \int\limits {a}^{b}; khoi phuc dau _ bi mat.
    latex = re.sub(
        r"(\\(?:int|sum|prod)\s*\\limits)\s*\{([^{}]+)\}\s*\^\s*\{",
        r"\1_{\2}^{",
        latex,
    )
    # Chuan hoa cac cach viet "do": ^\circ, ^{\circ}, \degree, \textdegree -> ° (Symbol 0xB0)
    latex = _DEG_RE.sub("\u00b0", latex)
    latex = latex.replace(r"\degree", "\u00b0").replace(r"\textdegree", "\u00b0")
    t = _Tok(latex)
    nodes = _parse_seq(t)
    return equation(nodes)


if __name__ == "__main__":
    from mtef_encode import encode_body, _trace
    for expr in [r"a^2 + b^2 = c^2",
                 r"\vec{AB} + \overparen{CD} = |x-1|",
                 r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}",
                 r"\int_0^1 x^2\,dx + \sum_{i=1}^n a_i"]:
        ast = latex_to_ast(expr)
        body = encode_body(ast)
        print("=" * 60)
        print("LaTeX:", expr, "->", len(body), "bytes")
        print(_trace(body))
