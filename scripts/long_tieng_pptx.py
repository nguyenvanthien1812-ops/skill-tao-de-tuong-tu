#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hệ Thống Tự Động Lồng Tiếng AI Chuẩn Phát Thanh Viên Cho Slide PowerPoint (Hybrid Offline CIT + Edge-TTS)
Tác giả: Thầy Nguyễn Văn Thiện - THCS Ứng Hòe
- Đọc nội dung lời giảng trong phần Notes của từng slide
- Ưu tiên 1 (Offline 100% - Cách 3 Tự động đánh thức): CIT Voice Studio (Giọng Nhân Bản của chính Thầy/Cô + 25 giọng 3 miền 48 kHz)
- Dự phòng (Online): Microsoft Edge Neural TTS (Cô Hoài My & Thầy Nam Minh)
- Đo chính xác 100% thời lượng từng file âm thanh MP3 (qua mutagen + bộ đọc khung MPEG dự phòng)
- Tạo kịch bản PowerShell lưu chuẩn UTF-8 BOM (utf-8-sig) + chuỗi đơn an toàn tuyệt đối với tên file tiếng Việt có dấu
- Tự động đặt thời gian chuyển slide (AdvanceTime) và xuất bảng mốc giây _SlideTimeline.json phục vụ Video Tương Tác!
"""

import sys
import os
import re
import json
import asyncio
import argparse
import subprocess
import tempfile
import shutil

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
        raise PermissionError("LỖI BẢN QUYỀN: Không tìm thấy hệ thống xác minh bản quyền (license_manager.py).")

_require_license()


try:
    from pptx import Presentation
except ImportError:
    print("[*] Đang tự động cài đặt thư viện python-pptx (lần đầu tiên)...")
    subprocess.run([sys.executable, "-m", "pip", "install", "python-pptx", "--quiet"])
    try:
        from pptx import Presentation
    except ImportError:
        print("[!] Không thể tự động cài đặt python-pptx. Vui lòng chạy 1_CAI_DAT_MOI_TRUONG.bat.")
        sys.exit(1)

try:
    import edge_tts
except ImportError:
    print("[*] Đang tự động cài đặt thư viện giọng đọc AI edge-tts...")
    subprocess.run([sys.executable, "-m", "pip", "install", "edge-tts", "--quiet"])
    import edge_tts

try:
    import cit_voice_bridge
except ImportError:
    cit_voice_bridge = None


EDGE_VOICE_MAP = {
    "1": ("vi-VN-HoaiMyNeural", "Cô Hoài My (Edge-TTS · Nữ miền Bắc)"),
    "2": ("vi-VN-NamMinhNeural", "Thầy Nam Minh (Edge-TTS · Nam miền Bắc)"),
    "hoaimy": ("vi-VN-HoaiMyNeural", "Cô Hoài My (Edge-TTS · Nữ miền Bắc)"),
    "namminh": ("vi-VN-NamMinhNeural", "Thầy Nam Minh (Edge-TTS · Nam miền Bắc)"),
    "vi-vn-hoaimyneural": ("vi-VN-HoaiMyNeural", "Cô Hoài My (Edge-TTS · Nữ miền Bắc)"),
    "vi-vn-namminhneural": ("vi-VN-NamMinhNeural", "Thầy Nam Minh (Edge-TTS · Nam miền Bắc)"),
}


def clean_text_for_tts(raw_text: str, preserve_cit_tags: bool = True) -> str:
    """Làm sạch nhẹ các ký tự trang trí Markdown để giọng đọc AI phát âm tự nhiên."""
    txt = str(raw_text).strip()
    txt = re.sub(r"[*_`#]+", "", txt)
    txt = txt.replace("->", ", ").replace("→", ", ").replace("⇒", " suy ra ")
    if not preserve_cit_tags:
        # Nếu dùng Edge-TTS: xóa các thẻ đặc trưng của CIT để không bị đọc thành chữ
        txt = re.sub(r"\[(?:nghỉ|nghi)\s+[^\]]+\]", ", ", txt, flags=re.IGNORECASE)
        txt = re.sub(r"\[(?:cười|cuoi|thở dài|tho dai|hắng giọng|hang giong)\]", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def get_exact_mp3_duration(mp3_path: str, fallback_text: str = "") -> float:
    """
    Đo chính xác thời lượng giây của file âm thanh vừa sinh:
    1. Ưu tiên thư viện mutagen (MP3/WAV) (chính xác 100%).
    2. Dự phòng: tự đọc header khung MPEG Layer III thuần Python.
    3. Dự phòng cuối: ước lượng theo tốc độ đọc tiếng Việt (~13.5 ký tự/giây).
    """
    try:
        from mutagen import File as MutagenFile
        audio = MutagenFile(mp3_path)
        if audio and audio.info and audio.info.length > 0.2:
            return float(audio.info.length)
    except Exception:
        pass

    try:
        data = open(mp3_path, "rb").read()
        pos = 0
        if data[:3] == b"ID3" and len(data) >= 10:
            tag_size = (
                ((data[6] & 0x7F) << 21)
                | ((data[7] & 0x7F) << 14)
                | ((data[8] & 0x7F) << 7)
                | (data[9] & 0x7F)
            )
            pos = 10 + tag_size

        br_v1_l3 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0]
        br_v2_l3 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0]
        sr_table = {
            3: [44100, 48000, 32000, 0],
            2: [22050, 24000, 16000, 0],
            0: [11025, 12000, 8000, 0],
        }
        total_sec = 0.0
        frames = 0
        n = len(data)
        while pos + 4 <= n:
            if data[pos] == 0xFF and (data[pos + 1] & 0xE0) == 0xE0:
                b1, b2 = data[pos + 1], data[pos + 2]
                ver_id = (b1 >> 3) & 0x03
                layer = (b1 >> 1) & 0x03
                br_idx = (b2 >> 4) & 0x0F
                sr_idx = (b2 >> 2) & 0x03
                pad = (b2 >> 1) & 0x01
                if ver_id != 1 and layer == 1 and 0 < br_idx < 15 and sr_idx < 3:
                    sr = sr_table[ver_id][sr_idx]
                    br = (br_v1_l3[br_idx] if ver_id == 3 else br_v2_l3[br_idx]) * 1000
                    samples = 1152 if ver_id == 3 else 576
                    frame_len = int((samples * br // 8) // sr + pad)
                    if frame_len > 0:
                        total_sec += samples / float(sr)
                        pos += frame_len
                        frames += 1
                        continue
            pos += 1
        if frames > 5 and total_sec > 0.2:
            return total_sec
    except Exception:
        pass

    return max(4.0, len(fallback_text) / 13.5)


def ps_quote(val: str) -> str:
    """Đặt đường dẫn vào cặp nháy đơn PowerShell an toàn tuyệt đối với tiếng Việt, dấu cách, ký tự $."""
    return "'" + str(val).replace("'", "''") + "'"


async def generate_speech_edge(text, voice_name, output_path):
    """Sinh file âm thanh mp3 từ văn bản qua edge-tts (tự thử lại tối đa 3 lần nếu mạng chập chờn)."""
    last_err = None
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, voice_name, rate="+0%", volume="+0%")
            await communicate.save(output_path)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return
        except Exception as e:
            last_err = e
            await asyncio.sleep(1.0 * (attempt + 1))
    if last_err:
        raise last_err


def resolve_voice_selection(voice_choice: str = "auto", engine_choice: str = "auto") -> tuple[str, str, str]:
    """
    Phân giải lựa chọn giọng đọc -> (voice_id, voice_label, engine['cit'|'edge']).
    Hỗ trợ:
      - 'ask': Mở menu tương tác kèm chức năng nghe thử & chọn trên Web UI.
      - 'auto' / 'cit' / 'saved': Ưu tiên giọng đã lưu -> CIT Offline (Cách 3 Tự đánh thức) -> Edge-TTS dự phòng.
      - '1', '2', 'hoaimy', 'namminh': Giọng Edge-TTS tương thích ngược.
      - Tên giọng bất kỳ (VD: 'Thầy Thiện', 'Hải Đăng', 'Trúc Ly'...): Tự đánh thức CIT Voice Studio.
    """
    raw = str(voice_choice or "auto").strip()
    low = raw.lower()

    if low == "ask" and cit_voice_bridge is not None:
        vid, eng = cit_voice_bridge.interactive_voice_picker()
        if eng == "edge" or vid.lower() in EDGE_VOICE_MAP:
            return vid, f"{vid} (Edge-TTS)", "edge"
        return vid, f"{vid} (CIT Offline AI)", "cit"

    if engine_choice == "edge" or low in EDGE_VOICE_MAP:
        vid, lbl = EDGE_VOICE_MAP.get(low, EDGE_VOICE_MAP["1"])
        return vid, lbl, "edge"

    # Kiểm tra giọng đã lưu nếu user chọn auto / saved / cit
    if low in ("auto", "saved", "cit", "") and cit_voice_bridge is not None:
        prefs = cit_voice_bridge.load_voice_prefs()
        saved_vid = prefs.get("default_voice", "").strip()
        if saved_vid and low in ("auto", "saved", ""):
            if saved_vid.lower() in EDGE_VOICE_MAP or prefs.get("engine") == "edge":
                vid, lbl = EDGE_VOICE_MAP.get(saved_vid.lower(), (saved_vid, f"{saved_vid} (Edge-TTS)"))
                return vid, lbl, "edge"
            raw = saved_vid
            low = saved_vid.lower()

    # Thử dùng CIT Voice Studio (Cách 3 - Tự động đánh thức)
    if cit_voice_bridge is not None:
        cit_ready = cit_voice_bridge.ensure_cit_running(timeout=60, minimize=True, quiet=False)
        if cit_ready:
            cit_voices = cit_voice_bridge.get_cit_voices()
            if cit_voices:
                # Nếu là auto/cit -> chọn giọng đầu tiên (ưu tiên Giọng Nhân Bản của Thầy/Cô nếu có, hoặc Hải Đăng)
                if low in ("auto", "cit", "0", ""):
                    top = cit_voices[0]
                    return top["id"], cit_voice_bridge.format_voice_label(top), "cit"
                # Nếu người dùng gõ tên giọng (VD: 'Thầy Thiện', 'Trúc Ly')
                for v in cit_voices:
                    if v["id"].lower() == low or v["name"].lower() == low:
                        return v["id"], cit_voice_bridge.format_voice_label(v), "cit"
                # Nếu không khớp tuyệt đối -> khớp gần đúng (không phân biệt hoa thường)
                for v in cit_voices:
                    if low in v["id"].lower() or low in v["name"].lower():
                        return v["id"], cit_voice_bridge.format_voice_label(v), "cit"
                print(f"[!] Không tìm thấy giọng '{raw}' trong CIT Voice Studio. Dùng giọng mặc định: {cit_voices[0]['name']}")
                return cit_voices[0]["id"], cit_voice_bridge.format_voice_label(cit_voices[0]), "cit"
        else:
            print("[!] Máy chưa cài CIT Voice Studio (hoặc chưa sẵn sàng). Tự động dùng Edge-TTS dự phòng...")

    # Dự phòng an toàn Edge-TTS
    vid, lbl = EDGE_VOICE_MAP["1"]
    return vid, lbl, "edge"


def process_long_tieng(pptx_path, voice_choice="auto", output_pptx=None, engine_choice="auto", speed=1.0):
    pptx_path = os.path.abspath(pptx_path)
    if not os.path.exists(pptx_path):
        print(f"[X] Không tìm thấy file: {pptx_path}")
        return False

    voice_id, voice_label, engine = resolve_voice_selection(voice_choice, engine_choice)

    if not output_pptx:
        base, ext = os.path.splitext(pptx_path)
        output_pptx = f"{base}_DaLongTieng{ext}"
    else:
        output_pptx = os.path.abspath(output_pptx)

    print("=" * 68)
    print("      HỆ THỐNG TỰ ĐỘNG LỒNG TIẾNG AI CHO SLIDE POWERPOINT")
    print("        Tác giả: Thầy Nguyễn Văn Thiện - THCS Ứng Hòe")
    print("=" * 68)
    print(f"\n[*] File slide gốc    : {os.path.basename(pptx_path)}")
    print(f"[*] Giọng đọc AI chọn : {voice_label}")
    print(f"[*] Công cụ phát âm   : {'CIT Voice Studio (Offline 48kHz)' if engine == 'cit' else 'Microsoft Edge-TTS (Online)'}")

    prs = Presentation(pptx_path)
    total_slides = len(prs.slides)
    print(f"[*] Tổng số slide     : {total_slides} trang")

    temp_dir = tempfile.mkdtemp(prefix="audio_slides_")
    audio_files = {}
    py_durations = {}

    print("\n[*] Đang chuyển lời giảng (Notes) thành giọng đọc AI:")

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    has_any_notes = False
    for idx, slide in enumerate(prs.slides, start=1):
        raw_note = ""
        if slide.has_notes_slide:
            if slide.notes_slide.notes_text_frame:
                raw_note = slide.notes_slide.notes_text_frame.text
            else:
                for sh in slide.notes_slide.shapes:
                    if sh.has_text_frame and sh.text.strip() and not sh.text.strip().isdigit():
                        raw_note = sh.text
                        break

        note_text = clean_text_for_tts(raw_note, preserve_cit_tags=(engine == "cit"))

        if note_text:
            has_any_notes = True
            mp3_path = os.path.join(temp_dir, f"slide_{idx:02d}.mp3")
            print(f"    • Slide {idx:02d}: Đang đọc ({len(note_text)} ký tự)...", end="", flush=True)
            try:
                generated_ok = False
                if engine == "cit" and cit_voice_bridge is not None:
                    try:
                        generated_ok = cit_voice_bridge.generate_cit_speech(
                            note_text, voice_id, mp3_path, speed=speed, fmt="mp3"
                        )
                    except Exception as cit_err:
                        print(f"\n      [!] CIT gặp lỗi ({cit_err}), tự động chuyển Edge-TTS dự phòng cho slide {idx}...", end="", flush=True)
                        fallback_text = clean_text_for_tts(raw_note, preserve_cit_tags=False)
                        loop.run_until_complete(generate_speech_edge(fallback_text, "vi-VN-HoaiMyNeural", mp3_path))
                        generated_ok = True
                else:
                    loop.run_until_complete(generate_speech_edge(note_text, voice_id, mp3_path))
                    generated_ok = True

                if generated_ok and os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
                    audio_files[idx] = mp3_path
                    exact_len = get_exact_mp3_duration(mp3_path, note_text)
                    slide_dur = round(exact_len + 1.0, 1)
                    py_durations[idx] = slide_dur
                    print(f" [OK - {slide_dur:.1f}s]")
                else:
                    print(" [Trống]")
            except Exception as e:
                print(f"\n      [!] Lỗi khi đọc slide {idx}: {e}")
        else:
            py_durations[idx] = 5.0
            print(f"    • Slide {idx:02d}: Không có lời giảng Notes (đặt mặc định 5.0s)")

    loop.close()

    if not has_any_notes or not audio_files:
        print("\n[!] Chú ý: File PowerPoint này chưa có lời bình trong phần Notes của các slide.")
        print("    Vui lòng nhờ Trợ lý AI viết lời bình vào Notes trước (hoặc dùng them_loi_binh_pptx.py).")
        shutil.rmtree(temp_dir, ignore_errors=True)
        return False

    print(f"\n[*] Đã sinh xong {len(audio_files)} đoạn giọng đọc AI.")
    print("[*] Đang tự động nhúng âm thanh và cài thời gian chuyển trang vào PowerPoint...")

    timeline_json_path = os.path.splitext(output_pptx)[0] + "_SlideTimeline.json"
    timeline_raw_path = os.path.join(temp_dir, "slide_durations.txt")

    ps_lines = [
        '$ErrorActionPreference = "Stop"',
        f"$pptxPath = {ps_quote(pptx_path)}",
        f"$outPath = {ps_quote(output_pptx)}",
        f"$durLogPath = {ps_quote(timeline_raw_path)}",
        "if (Test-Path -LiteralPath $outPath) { Remove-Item -LiteralPath $outPath -Force }",
        "$durLines = @()",
        "$createdNewPP = $false",
        "$powerPoint = $null",
        "$presentation = $null",
        "try {",
        "    try {",
        '        $powerPoint = [Runtime.InteropServices.Marshal]::GetActiveObject("PowerPoint.Application")',
        "    } catch {",
        "        $powerPoint = New-Object -ComObject PowerPoint.Application",
        "        $createdNewPP = $true",
        "    }",
        "    $presentation = $powerPoint.Presentations.Open($pptxPath, [Microsoft.Office.Core.MsoTriState]::msoTrue, [Microsoft.Office.Core.MsoTriState]::msoFalse, [Microsoft.Office.Core.MsoTriState]::msoFalse)",
    ]

    for idx in range(1, total_slides + 1):
        mp3 = audio_files.get(idx)
        py_dur = py_durations.get(idx, 6.0)
        if mp3:
            ps_lines.append(
                f"""
    try {{
        $slide = $presentation.Slides.Item({idx})
        try {{
            while ($slide.TimeLine.MainSequence.Count -gt 0) {{
                $slide.TimeLine.MainSequence.Item(1).Delete()
            }}
        }} catch {{}}
        $shape = $slide.Shapes.AddMediaObject2({ps_quote(mp3)}, $false, $true, 20, 20, 40, 40)
        $shape.AnimationSettings.PlaySettings.PlayOnEntry = [Microsoft.Office.Core.MsoTriState]::msoTrue
        $shape.AnimationSettings.PlaySettings.HideWhileNotPlaying = [Microsoft.Office.Core.MsoTriState]::msoTrue
        $slide.SlideShowTransition.AdvanceOnTime = [Microsoft.Office.Core.MsoTriState]::msoTrue
        $durSec = {py_dur}
        $lenMs = 0
        try {{ $lenMs = [int]$shape.MediaFormat.Length }} catch {{ $lenMs = 0 }}
        if ($lenMs -gt 200) {{
            $comSec = [math]::Round(($lenMs / 1000.0) + 1.0, 1)
            if ($comSec -gt $durSec) {{ $durSec = $comSec }}
        }}
        $slide.SlideShowTransition.AdvanceTime = $durSec
        $durLines += "{idx}|$durSec"
    }} catch {{
        $durLines += "{idx}|{py_dur}"
    }}"""
            )
        else:
            ps_lines.append(
                f"""
    try {{
        $slide = $presentation.Slides.Item({idx})
        $slide.SlideShowTransition.AdvanceOnTime = [Microsoft.Office.Core.MsoTriState]::msoTrue
        $slide.SlideShowTransition.AdvanceTime = {py_dur}
        $durLines += "{idx}|{py_dur}"
    }} catch {{
        $durLines += "{idx}|{py_dur}"
    }}"""
            )

    ps_lines.extend([
        "    [System.IO.File]::WriteAllLines($durLogPath, $durLines, (New-Object System.Text.UTF8Encoding($false)))",
        "    $presentation.SaveAs($outPath)",
        '    Write-Host "[OK] Da nhung am thanh va thoi gian chuyen trang!"',
        "} finally {",
        "    if ($presentation -ne $null) { try { $presentation.Close() } catch {} }",
        "    if ($createdNewPP -and $powerPoint -ne $null) { try { $powerPoint.Quit() } catch {} }",
        "}",
    ])

    ps_script_path = os.path.join(temp_dir, "embed_audio.ps1")
    with open(ps_script_path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(ps_lines))

    def _export_timeline_json(dur_map: dict):
        timeline = []
        acc = 0.0
        for s_idx in range(1, total_slides + 1):
            dur = float(dur_map.get(s_idx, py_durations.get(s_idx, 6.0)))
            start_sec = round(acc, 1)
            end_sec = round(acc + dur, 1)
            acc = end_sec
            m1, s1 = int(start_sec // 60), int(start_sec % 60)
            m2, s2 = int(end_sec // 60), int(end_sec % 60)
            timeline.append({
                "slide": s_idx,
                "duration_sec": round(dur, 1),
                "start_sec": int(round(start_sec)),
                "end_sec": int(round(end_sec)),
                "start_mmss": f"{m1}:{s1:02d}",
                "end_mmss": f"{m2}:{s2:02d}",
            })
        payload = {
            "pptx_file": os.path.basename(output_pptx),
            "voice_used": voice_label,
            "engine": engine,
            "total_slides": total_slides,
            "total_duration_sec": int(round(acc)),
            "slides": timeline,
        }
        with open(timeline_json_path, "w", encoding="utf-8") as jf:
            json.dump(payload, jf, ensure_ascii=False, indent=2)
        return timeline_json_path, int(round(acc))

    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps_script_path],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )
        final_durs = dict(py_durations)
        if os.path.exists(timeline_raw_path):
            for line in open(timeline_raw_path, "r", encoding="utf-8").read().splitlines():
                if "|" in line:
                    k, v = line.split("|", 1)
                    try:
                        final_durs[int(k.strip())] = float(v.strip().replace(",", "."))
                    except Exception:
                        pass

        tl_path, total_sec = _export_timeline_json(final_durs)

        if os.path.exists(output_pptx) and os.path.getsize(output_pptx) > 0:
            mm, ss = total_sec // 60, total_sec % 60
            print("\n" + "=" * 68)
            print("  🎉 [LỒNG TIẾNG AI THÀNH CÔNG!]")
            print(f"  • File PowerPoint đã lồng tiếng: {output_pptx}")
            print(f"  • Tổng thời lượng dự kiến      : {mm} phút {ss:02d} giây ({total_sec}s)")
            print(f"  • Bảng mốc giây từng Slide     : {tl_path}")
            print("  • Bây giờ Thầy/Cô chỉ cần kéo file PPTX này vào 'XUAT_VIDEO_TU_PPTX.bat'")
            print("    là có ngay Video bài giảng MP4 hoàn chỉnh!")
            print("=" * 68)
            return True
        else:
            err_msg = (proc.stderr or proc.stdout or "PowerPoint chưa mở sẵn").strip()
            print(f"[!] Chú ý: Chưa thể nhúng tự động qua PowerPoint COM ({err_msg})")
            base_dir = os.path.splitext(pptx_path)[0] + "_AmThanh_AI"
            os.makedirs(base_dir, exist_ok=True)
            for idx, mp3 in audio_files.items():
                dest = os.path.join(base_dir, f"Slide_{idx:02d}_LoiGiang.mp3")
                shutil.copy2(mp3, dest)
            print(f"  👉 [GIẢI PHÁP TIỆN LỢI] Đã lưu toàn bộ {len(audio_files)} file âm thanh MP3 tại:")
            print(f"     {base_dir}")
            print(f"  👉 Đã xuất kèm bảng mốc giây từng slide tại: {tl_path}")
            return True
    except Exception as e:
        _export_timeline_json(py_durations)
        print(f"[!] Lỗi khi nhúng âm thanh: {e}")
        base_dir = os.path.splitext(pptx_path)[0] + "_AmThanh_AI"
        os.makedirs(base_dir, exist_ok=True)
        for idx, mp3 in audio_files.items():
            dest = os.path.join(base_dir, f"Slide_{idx:02d}_LoiGiang.mp3")
            shutil.copy2(mp3, dest)
        print(f"  👉 Đã lưu dự phòng toàn bộ {len(audio_files)} file âm thanh MP3 tại: {base_dir}")
        return True
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Lồng tiếng AI tự động vào slide PowerPoint (CIT Offline + Edge-TTS)")
    parser.add_argument("pptx", help="Đường dẫn file PowerPoint (.pptx)")
    parser.add_argument(
        "--voice",
        default="auto",
        help="auto (ưu tiên giọng đã lưu / CIT Offline), ask (mở menu chọn & nghe thử), 1/2 (Edge-TTS), hoặc tên giọng CIT (VD: 'Hải Đăng', 'Thầy Thiện')",
    )
    parser.add_argument("--engine", default="auto", choices=["auto", "cit", "edge"], help="Chọn engine phát âm")
    parser.add_argument("--speed", type=float, default=1.0, help="Tốc độ đọc (mặc định 1.0)")
    parser.add_argument("-o", "--output", help="Đường dẫn file xuất ra")
    args = parser.parse_args()

    process_long_tieng(args.pptx, args.voice, args.output, engine_choice=args.engine, speed=args.speed)


if __name__ == "__main__":
    main()
