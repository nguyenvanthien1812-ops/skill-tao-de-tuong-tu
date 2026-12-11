"""Small, conservative LaTeX normalizers shared by preview and MTEF parsing.

The project receives a lot of OCR/Gemini-style school-math LaTeX.  A very
common form is ``\\sqrt3`` / ``\\sqrt 5`` instead of an explicit braced
radicand.  TeX accepts some of those forms, but different renderers/parsers can
interpret the following atom differently.  Canonicalising the root argument
keeps the preview and the editable MathType MTEF tree in sync.
"""
from __future__ import annotations

import re

_SQRT = r"\sqrt"
_FRAC_COMMANDS = {"frac", "dfrac", "tfrac", "cfrac"}
_ONE_ARG_COMMANDS = {
    "mathrm", "textrm", "text", "mbox", "mathit", "mathbf", "boldsymbol",
    "operatorname", "widehat", "hat", "overline", "underline", "vec",
}


def _command_end(s: str, i: int) -> tuple[str, int]:
    """Read a TeX command at *i* (which must point at backslash)."""
    if i >= len(s) or s[i] != "\\":
        return "", i
    j = i + 1
    if j >= len(s):
        return "", j
    if s[j].isalpha():
        k = j
        while k < len(s) and s[k].isalpha():
            k += 1
        return s[j:k], k
    return s[j], j + 1


def _balanced_end(s: str, i: int, opener: str, closer: str) -> int:
    """Return end-exclusive index of a balanced group, or ``i`` if invalid."""
    if i >= len(s) or s[i] != opener:
        return i
    depth = 0
    j = i
    while j < len(s):
        c = s[j]
        if c == "\\":  # escaped delimiter / command; skip command token
            _, j2 = _command_end(s, j)
            j = max(j + 1, j2)
            continue
        if c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return i


def _skip_spaces(s: str, i: int) -> int:
    while i < len(s) and s[i].isspace():
        i += 1
    return i


def _argument_end(s: str, i: int) -> int:
    """Read one useful TeX/OCR atom starting at *i* and return end-exclusive.

    For digits we intentionally consume a whole numeric literal.  OCR commonly
    emits ``\\sqrt12`` intending ``\\sqrt{12}``, and this behaviour is more
    useful for school-math input than strict token-by-token TeX semantics.
    """
    i = _skip_spaces(s, i)
    if i >= len(s):
        return i

    if s[i] == "{":
        end = _balanced_end(s, i, "{", "}")
        return end if end > i else min(i + 1, len(s))

    if s[i] == "\\":
        name, end = _command_end(s, i)
        if not name:
            return min(i + 1, len(s))

        j = end
        if name == "sqrt":
            j = _skip_spaces(s, j)
            if j < len(s) and s[j] == "[":
                k = _balanced_end(s, j, "[", "]")
                if k > j:
                    j = k
            return _argument_end(s, j)

        if name in _FRAC_COMMANDS:
            for _ in range(2):
                j = _skip_spaces(s, j)
                k = _argument_end(s, j)
                if k <= j:
                    break
                j = k
            return j

        if name in _ONE_ARG_COMMANDS:
            j = _skip_spaces(s, j)
            k = _argument_end(s, j)
            return k if k > j else end

        # Symbols/functions like \alpha, \sin are one command token.
        return end

    # OCR-friendly whole number / decimal literal.
    if s[i].isdigit():
        m = re.match(r"\d+(?:[.,]\d+)?", s[i:])
        if m:
            return i + len(m.group(0))

    # Otherwise one TeX character atom (x, a, +, -, ...).
    return i + 1


def _normalize_sqrt_once(text: str) -> tuple[str, bool]:
    s = text or ""
    out: list[str] = []
    i = 0
    changed = False

    while i < len(s):
        if s.startswith(_SQRT, i):
            # Do not touch a longer command such as \sqrtest.
            after = i + len(_SQRT)
            if after < len(s) and s[after].isalpha():
                out.append(s[i])
                i += 1
                continue

            out.append(_SQRT)
            i = after

            # Preserve optional root index, canonicalising only the radicand.
            j = _skip_spaces(s, i)
            if j < len(s) and s[j] == "[":
                end_idx = _balanced_end(s, j, "[", "]")
                if end_idx > j:
                    out.append(s[j:end_idx])
                    i = end_idx
                else:
                    i = j
            else:
                i = j

            i = _skip_spaces(s, i)
            if i >= len(s):
                continue

            # Already canonical.  Do not skip the group: leaving its content in
            # the main scan lets nested unbraced roots be fixed too.
            if s[i] == "{":
                continue

            end = _argument_end(s, i)
            if end <= i:
                continue
            atom = s[i:end]
            out.append("{" + atom + "}")
            i = end
            changed = True
            continue

        out.append(s[i])
        i += 1

    return "".join(out), changed


def normalize_sqrt_groups(latex: str) -> str:
    """Canonicalise unbraced ``\\sqrt``/``\\sqrt[n]`` arguments.

    Examples:
      ``\\sqrt3`` -> ``\\sqrt{3}``
      ``\\sqrt 12`` -> ``\\sqrt{12}``
      ``\\sqrt\\alpha`` -> ``\\sqrt{\\alpha}``
      ``\\sqrt\\frac{a}{b}`` -> ``\\sqrt{\\frac{a}{b}}``
      ``\\sqrt[3]5`` -> ``\\sqrt[3]{5}``

    The pass is repeated a few times so nested forms are normalised as well.
    """
    s = latex or ""
    for _ in range(8):
        s2, changed = _normalize_sqrt_once(s)
        s = s2
        if not changed:
            break
    return s


# ---------------------------------------------------------------------------
# Chemical formula normalizer (\ce{...} mhchem -> standard LaTeX)
# ---------------------------------------------------------------------------
_CE_ARROW_RE = re.compile(r"(<=>|<->|->|<-)")


def _convert_ce_token_piece(piece: str) -> str:
    """Chuyen 1 manh cong thuc hoa hoc trong \\ce{...} (khong chua mui ten) sang LaTeX chuan."""
    s = piece.strip()
    if not s:
        return ""
    # Neu da la lenh LaTeX thuan (vd t^\circ, \Delta, \text{...}) thi giu nguyen cac lenh
    out: list[str] = []
    i = 0
    n = len(s)
    prev_was_chem_atom = False  # vua doc nguyen to hoac ) / ]

    while i < n:
        c = s[i]
        # Khoang trang
        if c.isspace():
            # Kiem tra mui ten ket tua ' v' hoac bay hoi ' ^' sau cong thuc
            j = i
            while j < n and s[j].isspace():
                j += 1
            if prev_was_chem_atom and j < n and s[j] == "v" and (j + 1 >= n or s[j + 1].isspace() or s[j + 1] in ",;+"):
                out.append(r"\downarrow")
                i = j + 1
                prev_was_chem_atom = False
                continue
            if prev_was_chem_atom and j < n and s[j] == "^" and (j + 1 >= n or s[j + 1].isspace() or s[j + 1] in ",;+"):
                out.append(r"\uparrow")
                i = j + 1
                prev_was_chem_atom = False
                continue
            out.append(" ")
            i = j
            prev_was_chem_atom = False
            continue

        # Lenh LaTeX co san ben trong \ce{...} (vd t^\circ, \Delta, \text{...})
        if c == "\\":
            name, end = _command_end(s, i)
            out.append(s[i:end])
            i = end
            prev_was_chem_atom = False
            continue

        # So mu / dien tich tuong minh ^{...} hoac ^2+ / ^- / ^+
        if c == "^":
            if i + 1 < n and s[i + 1] == "{":
                end = _balanced_end(s, i + 1, "{", "}")
                grp = s[i + 1:end] if end > i + 1 else "{}"
                # Dong vi o dau (vd ^{235}_{92}U) -> them {} truoc ^ neu chua co co so
                if not out or (out[-1].endswith(" ") or out[-1] in ("+", "=")):
                    out.append("{}")
                out.append("^" + grp)
                i = end if end > i + 1 else i + 2
                prev_was_chem_atom = False
                continue
            # ^\circ hoac ^3+ / ^2- / ^+ / ^-
            if i + 1 < n and s[i + 1] == "\\":
                _, end = _command_end(s, i + 1)
                out.append("^" + s[i + 1:end])
                i = end
                prev_was_chem_atom = False
                continue
            m_chg = re.match(r"(\d*[+-])", s[i + 1:])
            if m_chg:
                out.append("^{" + m_chg.group(1) + "}")
                i += 1 + len(m_chg.group(1))
                prev_was_chem_atom = False
                continue
            out.append("^")
            i += 1
            prev_was_chem_atom = False
            continue

        # Chi so duoi tuong minh _{...} hoac _2
        if c == "_":
            if i + 1 < n and s[i + 1] == "{":
                end = _balanced_end(s, i + 1, "{", "}")
                grp = s[i + 1:end] if end > i + 1 else "{}"
                out.append("_" + grp)
                i = end if end > i + 1 else i + 2
                prev_was_chem_atom = False
                continue
            m_sub = re.match(r"(\d+)", s[i + 1:])
            if m_sub:
                out.append("_{" + m_sub.group(1) + "}")
                i += 1 + len(m_sub.group(1))
                prev_was_chem_atom = False
                continue
            out.append("_")
            i += 1
            prev_was_chem_atom = False
            continue

        # Dau cham ngam nuoc: CuSO4.5H2O hoac CuSO4*5H2O
        if c in (".", "*") and prev_was_chem_atom:
            out.append(r"\cdot ")
            i += 1
            prev_was_chem_atom = False
            continue

        # Dau +/- o cuoi ion (dinh lien sau nguyen to/chi so, khong co khoang trang truoc)
        if c in ("+", "-") and prev_was_chem_atom and (i + 1 >= n or s[i + 1].isspace() or s[i + 1] in ",;)]}"):
            out.append("^{" + c + "}")
            i += 1
            prev_was_chem_atom = False
            continue

        # Chu cai -> gom nhom nguyen to / nhom chuc (giu thang dung bang \text{...})
        if c.isalpha():
            j = i
            while j < n and s[j].isalpha():
                j += 1
            word = s[i:j]
            # Neu la bien don 1 chu thuong di kem ^\circ (vd t^\circ) -> giu bien nghieng
            if len(word) == 1 and word.islower() and j < n and s[j] in ("^", "_"):
                out.append(word)
            else:
                out.append(r"\text{" + word + "}")
            i = j
            prev_was_chem_atom = True
            continue

        # Chu so
        if c.isdigit():
            j = i
            while j < n and s[j].isdigit():
                j += 1
            num = s[i:j]
            # Neu theo sau la +/- dinh lien (vd Fe3+ trong \ce{Fe3+}) va khong phai dau ion -> chi so duoi/dien tich
            if prev_was_chem_atom:
                if j < n and s[j] in ("+", "-") and (j + 1 >= n or s[j + 1].isspace() or s[j + 1] in ",;)"):
                    out.append("^{" + num + s[j] + "}")
                    i = j + 1
                    prev_was_chem_atom = False
                    continue
                out.append("_" + num if len(num) == 1 else "_{" + num + "}")
                i = j
                prev_was_chem_atom = True
                continue
            # He so ty luong dung truoc cong thuc (vd 2H2, 3OH-)
            out.append(num)
            i = j
            prev_was_chem_atom = False
            continue

        # Ngoac nhom (OH)3, [Fe(CN)6]
        if c in "()[]":
            out.append(c)
            i += 1
            prev_was_chem_atom = c in ")]"
            continue

        # Toan tu +, -, =, , ;
        out.append(c)
        i += 1
        prev_was_chem_atom = False

    return "".join(out)


def _convert_ce_body(body: str) -> str:
    """Chuyen toan bo noi dung ben trong \\ce{...} (gom ca mui ten ->, <=>, <->, <- va dieu kien [top][bot])."""
    s = (body or "").strip()
    if not s:
        return ""
    out: list[str] = []
    i = 0
    n = len(s)
    buf_start = 0

    def flush_piece(end_idx: int):
        chunk = s[buf_start:end_idx]
        if chunk.strip():
            out.append(_convert_ce_token_piece(chunk))

    while i < n:
        m = _CE_ARROW_RE.match(s, i)
        if m:
            flush_piece(i)
            arr = m.group(1)
            j = m.end()
            # Doc toi da 2 ngoac vuong tuy chon [top] va [bot] theo cu phap mhchem
            top_raw = None
            bot_raw = None
            if j < n and s[j] == "[":
                end1 = _balanced_end(s, j, "[", "]")
                if end1 > j:
                    top_raw = s[j + 1:end1 - 1]
                    j = end1
                    if j < n and s[j] == "[":
                        end2 = _balanced_end(s, j, "[", "]")
                        if end2 > j:
                            bot_raw = s[j + 1:end2 - 1]
                            j = end2
            top_tex = _convert_ce_token_piece(top_raw) if top_raw is not None else None
            bot_tex = _convert_ce_token_piece(bot_raw) if bot_raw is not None else None

            if top_tex is None and bot_tex is None:
                plain_map = {
                    "->": r" \rightarrow ",
                    "<-": r" \leftarrow ",
                    "<->": r" \leftrightarrow ",
                    "<=>": r" \rightleftharpoons ",
                }
                out.append(plain_map[arr])
            else:
                x_map = {
                    "->": r"\xrightarrow",
                    "<-": r"\xleftarrow",
                    "<->": r"\xleftrightarrow",
                    "<=>": r"\xrightleftharpoons",
                }
                cmd = x_map[arr]
                if bot_tex is not None:
                    out.append(f" {cmd}[{bot_tex}]{{{top_tex or ''}}} ")
                else:
                    out.append(f" {cmd}{{{top_tex or ''}}} ")
            i = j
            buf_start = j
            continue
        i += 1
    flush_piece(n)
    return re.sub(r"\s{2,}", " ", "".join(out)).strip()


def normalize_mhchem(latex: str) -> str:
    """Chuyen cac khoi \\ce{...} (mhchem Hoa hoc) sang LaTeX chuan truoc khi parse MTEF va render WMF."""
    s = latex or ""
    if r"\ce" not in s:
        return s
    out: list[str] = []
    i = 0
    n = len(s)
    while i < n:
        if s.startswith(r"\ce", i) and (i + 3 >= n or not s[i + 3].isalpha()):
            j = _skip_spaces(s, i + 3)
            if j < n and s[j] == "{":
                end = _balanced_end(s, j, "{", "}")
                if end > j:
                    inner = s[j + 1:end - 1]
                    out.append(_convert_ce_body(inner))
                    i = end
                    continue
        out.append(s[i])
        i += 1
    return "".join(out)


def normalize_latex_common(latex: str) -> str:
    """Chuan hoa chung (mhchem \\ce + \\sqrt khong ngoac) dung cho ca MTEF va WMF/MathJax."""
    return normalize_sqrt_groups(normalize_mhchem(latex or ""))
