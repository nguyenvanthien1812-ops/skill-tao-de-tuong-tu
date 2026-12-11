# -*- coding: utf-8 -*-
"""
mtef5_engine -- Bo chuyen doi LaTeX -> MathType OLE (MTEF v5, Equation.DSMT4)
100% Offline, thuan Python (khong can LibreOffice, khong can ket noi mang).
Dong bo truc tiep tu ban nang cap v2.0 cua latex2mathtypeweb.
"""
import os
import sys

_ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))


def convert_docx_offline(input_path: str, output_path: str, log=None, full_pt=None) -> dict:
    """Chuyen toan bo $...$ va $$...$$ trong file .docx (than bai, header, footer, footnote)
    sang MathType OLE MTEF v5 (100% Offline, dong bo co chu full_pt mac dinh 13pt)."""
    if _ENGINE_DIR not in sys.path:
        sys.path.insert(0, _ENGINE_DIR)
    # Trong che do offline tren may giao vien, dung truc tiep Matplotlib/PIL renderer
    # da nang cap de dat toc do sieu toc (khong can Node/MathJax/LibreOffice).
    prev_engine = os.environ.get("MATHTYPE_RENDER_ENGINE")
    if not prev_engine:
        os.environ["MATHTYPE_RENDER_ENGINE"] = "legacy"
    try:
        import docx_convert as _dc
        return _dc.convert_docx(
            input_path,
            output_path,
            log=log or (lambda *_a, **_k: None),
            full_pt=full_pt,
        )
    finally:
        if prev_engine is None:
            os.environ.pop("MATHTYPE_RENDER_ENGINE", None)
