"""
mtef_encode.py  --  MTEF v5 ENCODER (AST -> bytes)

Day la chieu NGUOC LAI cua decoder mtef.py cua ban. Moi ham enc_* o duoi
la nghich dao chinh xac cua mot ham read* trong mtef.py:

    read header (readRecord)  <->  encode_header
    readLine                  <->  enc_line
    readChar                  <->  enc_char
    readTMPL  + enc_variation  <->  enc_tmpl
    readPile                  <->  enc_pile
    readMatrix                <->  enc_matrix
    readEmbell                <->  enc_embell
    cay (makeAST)             <->  emit_node  (de quy + END marker)
    OLE 'Equation Native' hdr <->  wrap_equation_native

CACH KIEM THU (quan trong nhat):
    Vi ban da co decoder chay tot, hay round-trip:
        ast      = <decode mot cong thuc that cua ban>
        body     = encode_body(ast)
        ast2     = MTEF.OpenBytes(wrap_ole(body)).ast   # decoder cua ban
    roi so sanh ast == ast2. Sai o dau lo ngay o do.

PHAM VI v1: char, phan so, sub/sup/subsup, can/can bac n, ngoac (fence),
tong/tich/tich phan co can. Ma tran + dau phu (hat/dot/prime/vector) = phase 2,
da danh dau ro o duoi.
"""

import os
import struct
from record import (
    RecordType, OptionType, CharTypeface, SelectorType,
    MtAST, MtChar, MtTmpl, MtLine, MtPile, MtMatrix, MtEmbellRd,
    MtColorDef, MtColorDefIndex,
)

# ----------------------------------------------------------------------
# 1. Cac ham ghi byte co ban (nghich dao Helper.bytes2int + read)
# ----------------------------------------------------------------------
def u8(v):   return bytes([v & 0xFF])
def u16(v):  return struct.pack("<H", v & 0xFFFF)   # little-endian, giong reader
def u32(v):  return struct.pack("<I", v & 0xFFFFFFFF)
def cstr(s): return s.encode("ascii", "replace") + b"\x00"   # null-terminated


# ----------------------------------------------------------------------
# 2. Header MTEF (nghich dao phan dau readRecord)
#    Layout: ver u8, platform u8, product u8, version u8, versionSub u8,
#            application cstring, inline u8
#
#    KHUYEN NGHI: copy 'header' tu MOT cong thuc that da decode duoc de
#    MathType mo chac chan. Default duoi la gia tri Windows/MathType pho bien.
# ----------------------------------------------------------------------
def encode_header(mtef_ver=5, platform=1, product=0, version=7,
                  version_sub=10, application="DSMT7", inline=1):
    return (u8(mtef_ver) + u8(platform) + u8(product) + u8(version) +
            u8(version_sub) + cstr(application) + u8(inline))

# Header + phan dau chuan lay tu MOT cong thuc MathType THAT (DSMT7).
# STANDARD_PREAMBLE = ENCODING_DEF "WinAllBasicCodePages" + 4 FONT_DEF
# (Times New Roman, Symbol, Courier New, MT Extra) + EQN_PREFS.
# Day la phan Word/MathType CAN de render; thieu no -> cong thuc rong.
DEFAULT_HEADER = encode_header()
STANDARD_PREAMBLE = bytes.fromhex(
    "1357696e416c6c4261736963436f6465506167657300110554696d6573204e6577"
    "20526f6d616e00110353796d626f6c001105436f7572696572204e65770011044d"
    "5420457874726100120008213f458f442f4150f4100f475f4150f21f1e4150f415"
    "0f4100f445f425f48f425f4100f4100f435f4100f48f45f42a5f48f48f4100f4100"
    "f40f48f417f48f4100f412a5f445f45f45f45f45f410f0c0100010001020202020"
    "002000101010003000100040000"
)

# Cau truc phan EQN_PREFS trong STANDARD_PREAMBLE:
#   byte 0..73  : ENCODING_DEF + 4 FONT_DEF (Times New Roman, Symbol, Courier New, MT Extra)
#   byte 74..76 : 0x12 (EQN_PREFS), 0x00 (options), 0x08 (8 kich thuoc)
#   byte 77..93 : 8 kich thuoc dang nibble (Full=13pt, Sub=58%, SubSub=42%, Sym=150%,
#                 SubSym=100%, User1=75%, User2=150%, Inc=1pt)
#   byte 94..   : 30 khoang cach (spaces) + 12 kieu (styles)
_PREAMBLE_HEAD = STANDARD_PREAMBLE[:77]
_PREAMBLE_TAIL = STANDARD_PREAMBLE[94:]


def _encode_mtef_dims(dims):
    """Ma hoa danh sach (so_chuoi, don_vi) thanh chuoi byte nibble chuan MTEF v5.
    don_vi: 'in'=0, 'cm'=1, 'pt'=2, 'pc'=3, '%'=4. Ket thuc moi gia tri bang 0xF."""
    unit_map = {"in": 0, "cm": 1, "pt": 2, "pc": 3, "%": 4}
    nibbles = []
    for val_str, unit in dims:
        nibbles.append(unit_map[unit])
        for ch in val_str:
            if "0" <= ch <= "9":
                nibbles.append(ord(ch) - 48)
            elif ch == ".":
                nibbles.append(0xA)
            elif ch == "-":
                nibbles.append(0xB)
        nibbles.append(0xF)
    if len(nibbles) % 2 == 1:
        nibbles.append(0xF)
    out = bytearray()
    for i in range(0, len(nibbles), 2):
        out.append(((nibbles[i] & 0xF) << 4) | (nibbles[i + 1] & 0xF))
    return bytes(out)


def build_standard_preamble(full_pt=None):
    """Tao preamble MTEF v5 dong bo dung co chu (12pt, 13pt, 14pt...) voi WMF preview.
    Voi full_pt=13 (mac dinh), tra ve byte-for-byte trung khop STANDARD_PREAMBLE."""
    if full_pt is None:
        try:
            full_pt = float(os.getenv("MATHTYPE_FULL_PT", "13"))
        except (TypeError, ValueError):
            full_pt = 13.0
    else:
        full_pt = float(full_pt)
    if abs(full_pt - 13.0) < 1e-6:
        return STANDARD_PREAMBLE
    full_pt = max(6.0, min(72.0, full_pt))
    pt_str = str(int(round(full_pt))) if abs(full_pt - round(full_pt)) < 1e-6 else f"{full_pt:.1f}".rstrip("0").rstrip(".")
    sizes = [
        (pt_str, "pt"),
        ("58", "%"),
        ("42", "%"),
        ("150", "%"),
        ("100", "%"),
        ("75", "%"),
        ("150", "%"),
        ("1", "pt"),
    ]
    return _PREAMBLE_HEAD + _encode_mtef_dims(sizes) + _PREAMBLE_TAIL


# ----------------------------------------------------------------------
# 3. Cac record (nghich dao tung read*)
# ----------------------------------------------------------------------
def enc_end():
    # RecordType.END = 0 ; pop mot container ra khoi stack khi decode
    return u8(RecordType.END)


def enc_variation(v):
    # Nghich dao doc variation 1-2 byte trong readTMPL:
    #   decode: variation = (byte1 & 0x7F) | (byte2 << 8) neu byte1 co bit 0x80
    if v <= 0x7F:
        return u8(v)
    b1 = (v & 0x7F) | 0x80
    b2 = (v >> 8) & 0xFF
    return u8(b1) + u8(b2)


def enc_line(null=False):
    # readLine: option; (nudge); (lspace); (ruler); co bit Null -> line.null=True
    option = OptionType.MtefOptLineNull if null else 0   # 0x01
    return u8(RecordType.LINE) + u8(option)


def enc_char(typeface, mtcode, has_embell=False, func_start=False, bits8=None):
    # readChar: option; (nudge); typeface u8; (neu KHONG co NoMtcode) mtcode u16;
    #           (char8) bits8; (char16) bits16
    option = 0
    if func_start:
        option |= OptionType.MtefOptCharFuncStart   # 0x02
    if has_embell:
        option |= OptionType.MtefOptCharEmbell       # 0x01
    if bits8 is not None:
        option |= OptionType.MtefOptCharEncChar8     # 0x04 -> co bits8 (vi tri glyph trong font)
    out = u8(RecordType.CHAR) + u8(option) + u8(typeface | 0x80) + u16(mtcode)
    if bits8 is not None:
        out += u8(bits8)
    return out


def enc_tmpl(selector, variation, options=0):
    # readTMPL: option; (nudge); selector u8; variation(1-2 byte); options u8
    return (u8(RecordType.TMPL) + u8(0) + u8(selector) +
            enc_variation(variation) + u8(options))


def enc_pile(halign, valign):
    # readPile: option; (nudge); halign u8; valign u8
    return u8(RecordType.PILE) + u8(0) + u8(halign) + u8(valign)


def enc_matrix(valign, h_just, v_just, rows, cols, row_parts=None, col_parts=None):
    # MTEF v5 MATRIX: tag, options, valign, h_just, v_just, rows, cols, row_parts, col_parts
    # row_parts: ceil((rows + 1) / 4) bytes (2 bits per partition line)
    # col_parts: ceil((cols + 1) / 4) bytes (2 bits per partition line)
    rp_len = ((rows + 1) + 3) // 4
    cp_len = ((cols + 1) + 3) // 4
    rp = bytes(row_parts) if row_parts else (b"\x00" * rp_len)
    cp = bytes(col_parts) if col_parts else (b"\x00" * cp_len)
    if len(rp) < rp_len:
        rp = rp + b"\x00" * (rp_len - len(rp))
    if len(cp) < cp_len:
        cp = cp + b"\x00" * (cp_len - len(cp))
    return (u8(RecordType.MATRIX) + u8(0) + u8(valign) + u8(h_just) +
            u8(v_just) + u8(rows) + u8(cols) + rp[:rp_len] + cp[:cp_len])


def enc_embell(embell_type):
    # readEmbell: option; (nudge); embellType u8 (no END per embell; list ends with 1 END)
    return u8(RecordType.EMBELL) + u8(0) + u8(embell_type)


def enc_color_def(r, g, b, name=""):
    # MTEF v5 COLOR_DEF: tag(0x10), opt, 3x uint16 RGB (0..1000), optional cstr name
    opt = OptionType.MtefColorName if name else 0
    out = (u8(RecordType.COLOR_DEF) + u8(opt)
           + u16(int(round(r * 1000 / 255)))
           + u16(int(round(g * 1000 / 255)))
           + u16(int(round(b * 1000 / 255))))
    if name:
        out += cstr(name)
    return out


def enc_color(color_idx):
    return u8(RecordType.COLOR) + u8(color_idx)


# ----------------------------------------------------------------------
# 4. Cay -> stream (nghich dao makeAST)
#    makeAST dung stack: LINE(non-null)/TMPL/PILE/MATRIX/EMBELL day vao stack,
#    cac record sau la con cua no cho toi khi gap END thi pop.
#    => Khi encode: ghi record, ghi con de quy, roi ghi END (voi container).
#       LINE null thi tu dong (khong con, khong END).
#       CHAR la la (khong con, khong END).
# ----------------------------------------------------------------------
# --- nhom selector co cach ma hoa rieng (giong MathType that) ---
_S = SelectorType
SCRIPT_SELS = {_S.tmSUP, _S.tmSUB, _S.tmSUBSUP}
FENCE_SELS  = {_S.tmPAREN, _S.tmBRACK, _S.tmBRACE, _S.tmBAR, _S.tmDBAR,
               _S.tmFLOOR, _S.tmCEILING, _S.tmANGLE, _S.tmOBRACK}
BIGOP_SELS  = {_S.tmSUM, _S.tmPROD, _S.tmINTEG, _S.tmCOPROD, _S.tmUNION,
               _S.tmINTER, _S.tmINTOP, _S.tmSUMOP}
BAR_SELS    = {_S.tmOBAR, _S.tmUBAR}
HBRACE_SELS = {_S.tmHBRACE, _S.tmHBRACK}
BOX_SELS    = {_S.tmSTRIKE, _S.tmBOX}
# MathType co xu huong giu style/cramped-size cua mot so template cho node ke tiep.
# Neu khong reset sau radical, cac thanh phan dung ngay sau \sqrt/... co the bi nho
# bat thuong (vi du: \sqrt[3]{10+6\sqrt3}(\sqrt3-1) hoac 6+2\sqrt5-\sqrt5).
# Vi vay xem ROOT/LIM/HBRACE/ARROW la template doi co can duoc FULL reset.
_SIZE_CHANGERS = SCRIPT_SELS | BIGOP_SELS | {_S.tmROOT, _S.tmLIM, _S.tmHBRACE, _S.tmHBRACK, _S.tmARROW}
# Da doi chieu byte-for-byte voi file mau MathType that (fences.bin):
# - tmBAR dung MTCode co gian 0xEC07 (trai) / 0xEC08 (phai) trong fnEXPAND (0x96)
#   -> vua thang tap (khong cong thanh '(' nhu 0x007C), vua tu gian cao bao tron phan so/vector!
# - tmDBAR dung 0xEC09 / 0xEC0A; tmFLOOR dung 0xF8F0 / 0xF8FB; tmCEILING dung 0xF8EE / 0xF8F9.
FENCE_CHARS = {
    _S.tmPAREN:   (0x0028, 0x0029),
    _S.tmBRACK:   (0x005B, 0x005D),
    _S.tmBRACE:   (0x007B, 0x007D),
    _S.tmBAR:     (0xEC07, 0xEC08),
    _S.tmDBAR:    (0xEC09, 0xEC0A),
    _S.tmFLOOR:   (0xF8F0, 0xF8FB),
    _S.tmCEILING: (0xF8EE, 0xF8F9),
    _S.tmANGLE:   (0x2329, 0x232A),
    _S.tmOBRACK:  (0x301A, 0x301B),
}
ACCENT_SELS = {_S.tmHAT, _S.tmARC, _S.tmTILDE, _S.tmVEC}
ACCENT_CHAR = {
    _S.tmHAT:   0x0302,   # combining circumflex
    _S.tmARC:   0x2322,   # frown (cung tron chuan MathType)
    _S.tmTILDE: 0x0303,   # combining tilde
    _S.tmVEC:   0x20D7,   # combining right arrow above (default)
}
# (mtcode, typeface, bits8)
BIGOP_SPEC = {
    _S.tmSUM:    (0x2211, CharTypeface.fnSYMBOL,  0xE5),
    _S.tmPROD:   (0x220F, CharTypeface.fnSYMBOL,  0xD5),
    _S.tmINTEG:  (0x222B, CharTypeface.fnSYMBOL,  0xF2),
    _S.tmCOPROD: (0x2210, CharTypeface.fnMTEXTRA, 0x43),
    _S.tmUNION:  (0x22C3, CharTypeface.fnMTEXTRA, 0x55),
    _S.tmINTER:  (0x22C2, CharTypeface.fnMTEXTRA, 0x49),
}
BIGOP_CHAR  = {k: v[0] for k, v in BIGOP_SPEC.items()}
_INTERVAL_CHAR = {0: 0x0028, 1: 0x0029, 2: 0x005B, 3: 0x005D}


def emit_seq(nodes, out):
    """Emit mot day node anh em; chen FULL sau template doi co (script/bigop)
    neu con node phia sau -> giong MathType."""
    n = len(nodes)
    for k, node in enumerate(nodes):
        out = emit_node(node, out)
        if (k < n - 1 and node.tag == RecordType.TMPL
                and node.value.selector in _SIZE_CHANGERS):
            out += u8(RecordType.FULL)
    return out


def _emit_slot(line_node, out):
    """Mot slot: LINE NULL neu rong, nguoc lai LINE{noi dung}END."""
    if line_node is None or not getattr(line_node, "children", None):
        out += enc_line(null=True)
    else:
        out += enc_line(null=False)
        out = emit_seq(line_node.children, out)
        out += enc_end()
    return out


def emit_node(node, out):
    tag = node.tag

    if tag == RecordType.LINE:
        is_null = bool(getattr(node.value, "null", False)) if node.value else False
        if is_null:
            out += enc_line(null=True)
        else:
            out += enc_line(null=False)
            out = emit_seq(node.children, out)
            out += enc_end()

    elif tag == RecordType.TMPL:
        t = node.value
        sel = t.selector
        slots = node.children                      # cac LINE-slot tu builder

        if sel in SCRIPT_SELS:
            # [SUB] [slot duoi] [slot tren] ; thu tu luon [duoi, tren]
            out += enc_tmpl(sel, 0, 0)
            out += u8(RecordType.SUB)
            if sel == _S.tmSUP:
                out = _emit_slot(None, out)        # duoi rong
                out = _emit_slot(slots[0], out)    # tren = so mu
            elif sel == _S.tmSUB:
                out = _emit_slot(slots[0], out)    # duoi = chi so
                out = _emit_slot(None, out)        # tren rong
            else:                                  # tmSUBSUP
                out = _emit_slot(slots[0], out)    # duoi
                out = _emit_slot(slots[1], out)    # tren
            out += enc_end()

        elif sel == _S.tmROOT:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0], out)        # bieu thuc duoi can
            out += u8(RecordType.SUB)
            if t.variation == 0 or len(slots) < 2:
                out = _emit_slot(None, out)        # can bac 2 -> bac rong
            else:
                out = _emit_slot(slots[1], out)    # can bac n -> chi so bac
            out += enc_end()

        elif sel in FENCE_SELS:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0], out)        # noi dung ben trong
            lc, rc = FENCE_CHARS.get(sel, (0x0028, 0x0029))
            if t.variation & 0x01:
                out += enc_char(CharTypeface.fnEXPAND, lc)
            if t.variation & 0x02:
                out += enc_char(CharTypeface.fnEXPAND, rc)
            out += enc_end()

        elif sel == _S.tmINTERVAL:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0], out)
            lc = _INTERVAL_CHAR.get(t.variation & 0x0F, 0x0028)
            rc = _INTERVAL_CHAR.get((t.variation >> 4) & 0x0F, 0x0029)
            out += enc_char(CharTypeface.fnEXPAND, lc)
            out += enc_char(CharTypeface.fnEXPAND, rc)
            out += enc_end()

        elif sel in ACCENT_SELS:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0], out)        # noi dung ben duoi/tren dau phu
            if sel == _S.tmVEC:
                dir_bits = t.variation & 0x03
                if dir_bits == 0x01:
                    ac = 0x20D6   # left arrow
                elif dir_bits == 0x03:
                    ac = 0x20E1   # left-right arrow
                else:
                    ac = 0x20D7   # right arrow
            else:
                ac = ACCENT_CHAR.get(sel, 0x0302)
            out += enc_char(CharTypeface.fnEXPAND, ac)
            out += enc_end()

        elif sel in BAR_SELS or sel in BOX_SELS:
            out += enc_tmpl(sel, t.variation, t.options)
            out = _emit_slot(slots[0] if slots else None, out)
            out += enc_end()

        elif sel in HBRACE_SELS:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0] if slots else None, out)        # than chinh
            out += u8(RecordType.SUB)
            out = _emit_slot(slots[1] if len(slots) > 1 else None, out)  # nhan tren/duoi
            if sel == _S.tmHBRACE:
                bc = 0xFE37 if (t.variation & 0x01) else 0xFE38
            else:
                bc = 0x23B4 if (t.variation & 0x01) else 0x23B5
            out += enc_char(CharTypeface.fnEXPAND, bc)
            out += enc_end()

        elif sel == _S.tmLIM:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0] if slots else None, out)          # bieu thuc chinh (lim/max/min/=)
            out += u8(RecordType.SUB)
            out = _emit_slot(slots[1] if len(slots) > 1 else None, out) # can duoi
            out = _emit_slot(slots[2] if len(slots) > 2 else None, out) # can tren
            out += enc_end()

        elif sel == _S.tmARROW:
            out += enc_tmpl(sel, t.variation, 0)
            out += u8(RecordType.SUB)
            out = _emit_slot(slots[0] if slots else None, out)          # nhan tren
            out = _emit_slot(slots[1] if len(slots) > 1 else None, out) # nhan duoi
            out += u8(RecordType.FULL)
            if (t.variation & 0x30) == 0x10:
                ac = 0x2190
            elif (t.variation & 0x30) == 0x30:
                ac = 0x2194
            else:
                ac = 0x2192
            out += enc_char(CharTypeface.fnEXPAND, ac)
            out += enc_end()

        elif sel in BIGOP_SELS:
            out += enc_tmpl(sel, t.variation, 0)
            out = _emit_slot(slots[0] if slots else None, out)              # than (body)
            out += u8(RecordType.SUB)
            out = _emit_slot(slots[1] if len(slots) > 1 else None, out)     # can duoi
            out = _emit_slot(slots[2] if len(slots) > 2 else None, out)     # can tren
            out += u8(RecordType.SYM)
            if getattr(t, "op_char", None) is not None:
                out = emit_node(t.op_char, out)
            else:
                mc, tf, b8 = BIGOP_SPEC.get(sel, (0x2211, CharTypeface.fnSYMBOL, 0xE5))
                out += enc_char(tf, mc, bits8=b8)
            out += enc_end()

        else:                                      # tmFRACT va cac template khac
            out += enc_tmpl(sel, t.variation, t.options)
            for slot in slots:
                out = emit_node(slot, out)
            out += enc_end()

    elif tag == RecordType.PILE:
        p = node.value
        out += enc_pile(p.halign, p.valign)
        out = emit_seq(node.children, out)
        out += enc_end()

    elif tag == RecordType.MATRIX:
        m = node.value
        out += enc_matrix(
            m.valign, m.h_just, m.v_just, m.rows, m.cols,
            row_parts=getattr(m, "row_parts", None),
            col_parts=getattr(m, "col_parts", None),
        )
        for c in node.children:
            out = emit_node(c, out)
        out += enc_end()

    elif tag == RecordType.CHAR:
        c = node.value
        has_embell = bool(getattr(c, "embellishments", None)) or bool(node.children)
        func_start = bool(getattr(c, "options", 0) & OptionType.MtefOptCharFuncStart)
        out += enc_char(c.typeface, c.mtcode, has_embell=has_embell,
                        func_start=func_start, bits8=getattr(c, "bits8", None))
        if has_embell:
            for ch in node.children:
                out = emit_node(ch, out)
            out += enc_end()

    elif tag == RecordType.EMBELL:
        out += enc_embell(node.value.embellType)

    elif tag == RecordType.COLOR_DEF:
        cd = node.value
        r, g, b = cd.values[:3]
        out += enc_color_def(r, g, b, getattr(cd, "name", ""))

    elif tag == RecordType.COLOR:
        out += enc_color(node.value.index)

    elif tag in (RecordType.SUB, RecordType.SUB2, RecordType.SYM,
                 RecordType.SUBSYM, RecordType.FULL):
        out += u8(tag)

    return out


def encode_body(ast, header=None, preamble=None, wrap=True, full_pt=None):
    """ast: cay MtAST (root tag 0xff). Tra ve TOAN BO MTEF stream.
    Mac dinh nhung phan dau chuan (ENCODING_DEF + FONT_DEF + EQN_PREFS) va boc
    FULL ... END giong het cong thuc MathType that, de Word/MathType render dung."""
    if header is None:
        header = DEFAULT_HEADER
    if preamble is None:
        preamble = build_standard_preamble(full_pt)
    out = bytearray()
    out += header
    out += preamble
    if wrap:
        out += u8(RecordType.FULL)        # 0x0a: marker co chu day du (giong that)
    for child in ast.children:
        out = emit_node(child, out)
    if wrap:
        out += enc_end()                  # END duoi (sentinel) khop MathType
    return bytes(out)


# ----------------------------------------------------------------------
# 5. Boc OLE 'Equation Native' (nghich dao MTEF.Open EQNOLEFILEHDR 28 byte)
#    cbHdr u16=28 ; version u32 ; cf u16 ; cbSize u32 = len(mtef) ; pad -> 28
# ----------------------------------------------------------------------
OLE_CB_HDR = 28
def wrap_equation_native(mtef_stream, version=0x00020000, cf=0x0000):
    hdr = bytearray()
    hdr += u16(OLE_CB_HDR)        # cbHdr  @0
    hdr += u32(version)           # version @2
    hdr += u16(cf)                # cf     @6
    hdr += u32(len(mtef_stream))  # cbSize @8
    hdr += b"\x00" * (OLE_CB_HDR - len(hdr))   # reserved -> du 28 byte
    assert len(hdr) == OLE_CB_HDR
    return bytes(hdr) + mtef_stream
    # B2 (file rieng): goi stream nay vao CFB voi cac stream
    # 'Equation Native', '\1Ole', '\1CompObj'(ProgID=Equation.DSMT4) -> oleObjectN.bin


# ----------------------------------------------------------------------
# 6. Builder: LaTeX-construct -> cay MtAST (de ban lap tu LaTeX parser)
#    Cac order slot/variation duoi la theo hieu biet tu record.py;
#    nhung cho danh dau (?) hay round-trip kiem chung bang decoder cua ban.
# ----------------------------------------------------------------------
def Char(mtcode, typeface=CharTypeface.fnVARIABLE, bits8=None, func_start=False):
    c = MtChar(); c.typeface = typeface; c.mtcode = mtcode
    c.bits8 = bits8                      # None = KHONG co char8 (chu/so thuong)
    if func_start:
        c.options |= OptionType.MtefOptCharFuncStart
    return MtAST(RecordType.CHAR, c, [])

def function_text(text):
    """Tao ten ham MathType chu dung; ky tu dau mang co FuncStart."""
    return [Char(ord(ch), CharTypeface.fnFUNCTION, func_start=(i == 0))
            for i, ch in enumerate(text)]

def text_char(ch):
    """Chon typeface theo kinh nghiem: chu->VARIABLE, so->NUMBER, con lai->TEXT."""
    o = ord(ch)
    if ch.isdigit():       tf = CharTypeface.fnNUMBER
    elif ch.isalpha():     tf = CharTypeface.fnVARIABLE
    else:                  tf = CharTypeface.fnTEXT
    return Char(o, tf)

def Line(children, null=False):
    ln = MtLine(); ln.null = null
    return MtAST(RecordType.LINE, ln, list(children))

def Tmpl(selector, variation, slots, options=0):
    """slots: list cac list-node; moi slot thanh mot LINE con cua template."""
    t = MtTmpl(); t.selector = selector; t.variation = variation; t.options = options
    children = [Line(slot) for slot in slots]
    return MtAST(RecordType.TMPL, t, children)

# --- cac construct hay gap ---
def frac(num, den):
    return Tmpl(SelectorType.tmFRACT, 0, [num, den])             # tu, mau

def sup(exp):
    # dat SAU char goc: [base, sup(...)] ; template chi chua slot mu
    return Tmpl(SelectorType.tmSUP, 0, [exp])

def sub(idx):
    return Tmpl(SelectorType.tmSUB, 0, [idx])

def subsup(idx, exp):
    return Tmpl(SelectorType.tmSUBSUP, 0, [idx, exp])            # (?) thu tu sub,sup

def sqrt(rad):
    return Tmpl(SelectorType.tmROOT, 0, [rad])                   # tvROOT_SQ = 0

def nth_root(rad, index):
    return Tmpl(SelectorType.tmROOT, 1, [rad, index])            # (?) tvROOT_NTH=1, thu tu slot

def fenced(inner, left=True, right=True, kind=SelectorType.tmPAREN):
    var = (0x0001 if left else 0) | (0x0002 if right else 0)    # tvFENCE_L | tvFENCE_R
    return Tmpl(kind, var, [inner])

def hat(content):
    """\\widehat / \\hat (dau mu rong, dung cho ky hieu goc) -> tmHAT."""
    return Tmpl(SelectorType.tmHAT, 0, [content])

def vec(content, direction="right", under=False):
    """\\vec / \\overrightarrow / \\overleftarrow / \\overleftrightarrow / \\underrightarrow -> tmVEC."""
    var = {"left": 0x01, "right": 0x02, "both": 0x03}.get(direction, 0x02)
    if under:
        var |= 0x04
    return Tmpl(SelectorType.tmVEC, var, [content])

def arc(content):
    """\\overparen / \\wideparen / \\overset{\\frown}{...} -> tmARC."""
    return Tmpl(SelectorType.tmARC, 0, [content])

def tilde(content):
    """\\widetilde / \\tilde -> tmTILDE."""
    return Tmpl(SelectorType.tmTILDE, 0, [content])

def overbar(content, double=False):
    """\\overline / \\bar -> tmOBAR."""
    return Tmpl(SelectorType.tmOBAR, 0x01 if double else 0x00, [content])

def underbar(content, double=False):
    """\\underline -> tmUBAR."""
    return Tmpl(SelectorType.tmUBAR, 0x01 if double else 0x00, [content])

def hbrace(content, label=None, top=True):
    """\\overbrace / \\underbrace -> tmHBRACE."""
    var = 0x01 if top else 0x00
    return Tmpl(SelectorType.tmHBRACE, var, [content, label or []])

def hbrack(content, label=None, top=True):
    """\\overbracket / \\underbracket -> tmHBRACK."""
    var = 0x01 if top else 0x00
    return Tmpl(SelectorType.tmHBRACK, var, [content, label or []])

def lim_tmpl(main, lower=None, upper=None):
    """\\lim / \\max / \\min / \\overset / \\underset / \\stackrel -> tmLIM."""
    var = (0x10 if lower else 0) | (0x20 if upper else 0)
    return Tmpl(SelectorType.tmLIM, var, [main, lower or [], upper or []])

def arrow_tmpl(direction="right", top=None, bottom=None):
    """\\xrightarrow / \\xleftarrow / \\xleftrightarrow -> tmARROW."""
    var = {"left": 0x10, "right": 0x20, "both": 0x30}.get(direction, 0x20)
    if top:
        var |= 0x04
    if bottom:
        var |= 0x08
    return Tmpl(SelectorType.tmARROW, var, [top or [], bottom or []])

def bigop(selector, lower=None, upper=None, body=None, variation=None, op_char=None):
    """\\int / \\iint / \\iiint / \\oint / \\sum / \\prod / \\coprod / \\bigcup / \\bigcap / \\bigoplus..."""
    if variation is None:
        if selector == SelectorType.tmINTEG:
            var = 0x0001 | 0x0100  # tvINT_1 | tvINT_EXPAND
        else:
            var = 0x0040           # tvBO_SUM (limits above/below)
        if lower:
            var |= 0x0010          # tvBO_LOWER
        if upper:
            var |= 0x0020          # tvBO_UPPER
    else:
        var = variation
    node = Tmpl(selector, var, [body or [], lower or [], upper or []])
    node.value.op_char = op_char
    return node

def interval(inner, left_ch, right_ch):
    """Nua khoang / khoang khac ngoac hai ben: [a;b), (a;b], ]a;b[ -> tmINTERVAL."""
    lmap = {"(": 0x00, ")": 0x01, "[": 0x02, "]": 0x03}
    rmap = {"(": 0x00, ")": 0x10, "[": 0x20, "]": 0x30}
    var = lmap.get(left_ch, 0x00) | rmap.get(right_ch, 0x10)
    return Tmpl(SelectorType.tmINTERVAL, var, [inner])

def strike(content, var=0x02):
    """\\cancel (0x02), \\bcancel (0x04), \\xcancel (0x06) -> tmSTRIKE."""
    return Tmpl(SelectorType.tmSTRIKE, var, [content])

def boxed(content, round_corners=False):
    """\\boxed -> tmBOX (all 4 sides)."""
    var = 0x1E | (0x01 if round_corners else 0x00)
    return Tmpl(SelectorType.tmBOX, var, [content])

def pack_parts(lines):
    """Pack list of 2-bit partition styles (0=none,1=solid,2=dashed,3=dotted) into MTEF bytes."""
    nbytes = (len(lines) + 3) // 4
    buf = bytearray(nbytes)
    for i, val in enumerate(lines):
        buf[i // 4] |= (val & 0x03) << ((i % 4) * 2)
    return bytes(buf)

def matrix(rows_cells, valign=1, h_just=2, v_just=1, row_parts=None, col_parts=None):
    """Tao ban ghi MTEF v5 MATRIX chuan (rows x cols LINE slots)."""
    nrows = max(1, len(rows_cells))
    ncols = max(1, max((len(r) for r in rows_cells), default=1))
    m = MtMatrix()
    m.valign = valign
    m.h_just = h_just
    m.v_just = v_just
    m.rows = nrows
    m.cols = ncols
    m.row_parts = row_parts
    m.col_parts = col_parts
    children = []
    for r in rows_cells:
        padded = list(r) + [[] for _ in range(ncols - len(r))]
        for cell in padded:
            children.append(Line(cell))
    return MtAST(RecordType.MATRIX, m, children)

def embell_char(char_node, embell_type):
    """Gan embellishment (dot/ddot/dddot/not/prime...) vao 1 CHAR node."""
    eb = MtEmbellRd()
    eb.embellType = embell_type
    char_node.children.append(MtAST(RecordType.EMBELL, eb, []))
    return char_node

def color_def(r, g, b, name=""):
    cd = MtColorDef()
    cd.values = [r, g, b]
    cd.name = name
    return MtAST(RecordType.COLOR_DEF, cd, [])

def color_ref(index):
    cr = MtColorDefIndex()
    cr.index = index
    return MtAST(RecordType.COLOR, cr, [])

def equation(nodes):
    """Boc danh sach node thanh mot equation hoan chinh (1 LINE goc)."""
    root = MtAST(0xff, None, [Line(nodes)])
    return root


# ----------------------------------------------------------------------
# 7. Self-test: dung "a^2 + b^2 = c^2", encode, in hex + trace tag
# ----------------------------------------------------------------------
def _trace(mtef_stream):
    """Doc lai nhanh chuoi tag de mat kiem tra (khong phai decoder day du)."""
    names = {v: k for k, v in vars(RecordType).items() if isinstance(v, int)}
    i = 0
    # bo qua header: 5 byte + app cstring + 1 byte inline
    i = 5
    while mtef_stream[i] != 0: i += 1
    i += 1 + 1
    depth, seq = 0, []
    while i < len(mtef_stream):
        tag = mtef_stream[i]; i += 1
        if tag == RecordType.END:
            depth -= 1; seq.append("  " * depth + "END"); continue
        nm = names.get(tag, f"?{tag}")
        if tag == RecordType.CHAR:
            opt = mtef_stream[i]; tf = mtef_stream[i+1]
            code = struct.unpack("<H", mtef_stream[i+2:i+4])[0]; i += 4
            seq.append("  " * depth + f"CHAR tf={tf} code=0x{code:04x} '{chr(code) if 32<=code<127 else '?'}'")
        elif tag == RecordType.LINE:
            opt = mtef_stream[i]; i += 1
            null = bool(opt & OptionType.MtefOptLineNull)
            seq.append("  " * depth + f"LINE{' (null)' if null else ''}")
            if not null: depth += 1
        elif tag == RecordType.TMPL:
            opt = mtef_stream[i]; sel = mtef_stream[i+1]; i += 2
            b1 = mtef_stream[i]; i += 1
            var = b1
            if b1 & 0x80:
                var = (b1 & 0x7F) | (mtef_stream[i] << 8); i += 1
            i += 1  # options
            selnames = {v: k for k, v in vars(SelectorType).items() if isinstance(v, int)}
            seq.append("  " * depth + f"TMPL {selnames.get(sel, sel)} var={var}")
            depth += 1
        else:
            seq.append("  " * depth + nm)
    return "\n".join(seq)


if __name__ == "__main__":
    # a^2 + b^2 = c^2
    nodes = [
        text_char("a"), sup([text_char("2")]),
        text_char("+"),
        text_char("b"), sup([text_char("2")]),
        text_char("="),
        text_char("c"), sup([text_char("2")]),
    ]
    ast = equation(nodes)
    body = encode_body(ast)
    full = wrap_equation_native(body)

    print("MTEF stream:", len(body), "bytes | Equation Native:", len(full), "bytes")
    print("\n--- hex (MTEF body) ---")
    print(" ".join(f"{b:02x}" for b in body))
    print("\n--- tag trace (kiem tra cau truc) ---")
    print(_trace(body))


# ----------------------------------------------------------------------
# 8. Doc header tu mot cong thuc MathType THAT (giam rui ro MathType khong mo)
#    Tach 28-byte OLE header, roi doc prefix MTEF de tai su dung y nguyen.
# ----------------------------------------------------------------------
def strip_ole_header(equation_native):
    """Bo 28-byte EQNOLEFILEHDR, tra ve MTEF stream (bat dau bang mMtefVer)."""
    if len(equation_native) < OLE_CB_HDR:
        return equation_native
    cb_hdr = struct.unpack("<H", equation_native[0:2])[0]
    if cb_hdr != OLE_CB_HDR:
        return equation_native            # co the da la MTEF tho
    return equation_native[OLE_CB_HDR:]


def read_header(mtef_stream):
    """Tra ve (header_bytes, fields) tu dau mot MTEF stream."""
    i = 5
    end = mtef_stream.index(b"\x00", i)   # ket thuc application cstring
    i = end + 1 + 1                       # + null + inline byte
    header_bytes = bytes(mtef_stream[:i])
    fields = {
        "mtef_ver": mtef_stream[0], "platform": mtef_stream[1],
        "product": mtef_stream[2], "version": mtef_stream[3],
        "version_sub": mtef_stream[4],
        "application": mtef_stream[5:end].decode("ascii", "replace"),
        "inline": mtef_stream[end + 1],
    }
    return header_bytes, fields
