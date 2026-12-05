# -*- coding: utf-8 -*-
"""
Bộ công cụ Thẩm định Đề thi Đa Môn Chuẩn CT GDPT 2018
======================================================
Gồm 6 module chính:
  - exam_extractor   : Đọc file Đề + HDC + Ma trận & Bản đặc tả → ExamData
  - yccd_checker     : Nạp kho YCCĐ CT GDPT 2018 & kiểm toán Bản đặc tả
  - exam_validator   : Kiểm tra trọn bộ 45 tiêu chí (8 nhóm A–H, hỗ trợ N/A) → ValidationReport
  - report_generator : Xuất Word biên bản + Excel dashboard (2 sheets) + kế hoạch sửa
  - auto_fixer       : Thực hiện sửa tự động các lỗi được duyệt (kể cả H02 an toàn)
  - exam_reviewer_cli: CLI entry point – pipeline hoàn chỉnh đa môn
"""

__version__ = "2.0.0"
__author__  = "Bộ công cụ Thẩm định Đề thi"
