#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cit_voice_bridge.py — Cầu nối thông minh CIT Voice Studio (Offline 100% + Nhân bản giọng Thầy/Cô)
=================================================================================================
Tác giả: Thầy Nguyễn Văn Thiện - THCS Ứng Hòe

Tính năng chính:
1. Tự động phát hiện & "đánh thức" CIT Voice Studio chạy ngầm khi cần (Cách 3 - Auto-Wake on Demand).
2. Cài đặt tự động 1-Click CIT Voice Studio từ GitHub Releases chính thức (không cần quyền Admin).
3. Lấy danh sách toàn bộ giọng đọc (ưu tiên Giọng Nhân Bản của Thầy/Cô lên đầu + 25 giọng 3 miền).
4. Nghe thử giọng đọc trực tiếp qua Loa máy tính (--preview) hoặc Trang Web Nghe Thử Trực Quan (--web-ui).
5. Ghi nhớ giọng đọc ưa thích của giáo viên tại ~/.gemini/cit_voice_config.json.
6. Dự phòng tự động Edge-TTS nếu máy chưa cài CIT Voice Studio.
"""

import os
import sys
import json
import time
import socket
import asyncio
import argparse
import tempfile
import webbrowser
import subprocess
import urllib.parse
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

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
    import requests
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "requests", "--quiet"])
    import requests

# ─── CẤU HÌNH MẶC ĐỊNH ────────────────────────────────────────────────────────
CIT_BASE_URL = os.environ.get("CIT_VOICE_URL", "http://127.0.0.1:8001").rstrip("/")
CIT_PREFS_PATH = Path.home() / ".gemini" / "cit_voice_config.json"
CIT_GITHUB_LATEST_API = "https://api.github.com/repos/Cuongyd196/cit-voice-studio/releases/latest"
CIT_FALLBACK_INSTALLER_URL = (
    "https://github.com/Cuongyd196/cit-voice-studio/releases/download/1.0.6/"
    "CIT-Voice-Studio-v1.0.6-win-x86_64.exe"
)
DEFAULT_SAMPLE_TEXT = "Xin chào các em học sinh! Hôm nay thầy trò chúng ta cùng khám phá nội dung bài học mới nhé."

EDGE_VOICES = [
    {
        "id": "vi-VN-HoaiMyNeural",
        "name": "Cô Hoài My (Edge-TTS)",
        "gender": "female",
        "region": "North",
        "description": "Nữ · Miền Bắc · Trực tuyến dự phòng",
        "engine": "edge",
        "is_cloned": False,
    },
    {
        "id": "vi-VN-NamMinhNeural",
        "name": "Thầy Nam Minh (Edge-TTS)",
        "gender": "male",
        "region": "North",
        "description": "Nam · Miền Bắc · Trực tuyến dự phòng",
        "engine": "edge",
        "is_cloned": False,
    },
]


# ─── QUẢN LÝ CẤU HÌNH GIỌNG ƯA THÍCH ───────────────────────────────────────────
def load_voice_prefs() -> dict:
    if CIT_PREFS_PATH.exists():
        try:
            return json.loads(CIT_PREFS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"default_voice": "", "engine": "auto"}


def save_voice_prefs(voice_id: str, engine: str = "auto") -> dict:
    CIT_PREFS_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = {"default_voice": voice_id, "engine": engine}
    CIT_PREFS_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


# ─── TÌM & KIỂM TRA TRẠNG THÁI CIT VOICE STUDIO ─────────────────────────────────
def find_cit_exe() -> Path | None:
    """Tìm đường dẫn CIT-Voice-Studio.exe đã cài đặt trên Windows."""
    candidates = []
    local_app = os.environ.get("LOCALAPPDATA", "")
    prog_files = os.environ.get("ProgramFiles", "")
    prog_x86 = os.environ.get("ProgramFiles(x86)", "")
    for base in (local_app, prog_files, prog_x86):
        if base:
            candidates.append(Path(base) / "Programs" / "CIT Voice Studio" / "CIT-Voice-Studio.exe")
            candidates.append(Path(base) / "CIT Voice Studio" / "CIT-Voice-Studio.exe")

    for p in candidates:
        if p.is_file():
            return p

    # Quét thêm trong Windows Registry (Inno Setup Uninstall Key)
    if sys.platform == "win32":
        try:
            import winreg
            subkey = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{8F2A5C41-9D3E-4B7A-A1C6-3E8D5F0B2764}_is1"
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(hive, subkey) as k:
                        loc = str(winreg.QueryValueEx(k, "InstallLocation")[0]).strip()
                        exe = Path(loc) / "CIT-Voice-Studio.exe"
                        if exe.is_file():
                            return exe
                except OSError:
                    continue
        except Exception:
            pass
    return None


def is_cit_healthy(timeout: float = 1.5) -> tuple[bool, bool, dict]:
    """Trả về (reachable, ready, health_json)."""
    try:
        r = requests.get(f"{CIT_BASE_URL}/health", timeout=timeout)
        if r.status_code == 200:
            data = r.json()
            ready = str(data.get("status", "")).lower() == "ok"
            return True, ready, data
        return True, False, {}
    except Exception:
        return False, False, {}


def _minimize_cit_window():
    """Thu nhỏ cửa sổ CIT Voice Studio xuống Taskbar để không che màn hình giáo viên."""
    if sys.platform != "win32":
        return
    ps_cmd = (
        'Add-Type -TypeDefinition \'using System; using System.Runtime.InteropServices; '
        'public class Win32Show { [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow); }\'; '
        'Get-Process | Where-Object { $_.MainWindowTitle -like "*CIT Voice Studio*" -and $_.MainWindowHandle -ne 0 } | '
        'ForEach-Object { [Win32Show]::ShowWindow($_.MainWindowHandle, 6) | Out-Null }'
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            capture_output=True,
            timeout=5,
            creationflags=0x08000000,  # CREATE_NO_WINDOW
        )
    except Exception:
        pass


def _focus_cit_window():
    """Đưa cửa sổ CIT Voice Studio lên phía trước để giáo viên thu âm nhân bản giọng."""
    if sys.platform != "win32":
        return
    ps_cmd = (
        'Add-Type -TypeDefinition \'using System; using System.Runtime.InteropServices; '
        'public class Win32Focus { [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow); '
        '[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd); }\'; '
        'Get-Process | Where-Object { $_.MainWindowTitle -like "*CIT Voice Studio*" -and $_.MainWindowHandle -ne 0 } | '
        'ForEach-Object { [Win32Focus]::ShowWindow($_.MainWindowHandle, 9) | Out-Null; [Win32Focus]::SetForegroundWindow($_.MainWindowHandle) | Out-Null }'
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            capture_output=True,
            timeout=5,
            creationflags=0x08000000,
        )
    except Exception:
        pass


def ensure_cit_running(timeout: int = 60, minimize: bool = True, quiet: bool = False) -> bool:
    """
    CÁCH 3 (Tự động đánh thức khi cần):
    - Nếu CIT Voice Studio đang chạy và sẵn sàng -> trả True ngay.
    - Nếu chưa chạy -> tìm CIT-Voice-Studio.exe, tự khởi chạy ngầm và chờ nạp xong model AI.
    - Nếu minimize=True -> tự thu nhỏ cửa sổ CIT xuống Taskbar sau khi nạp xong.
    """
    reachable, ready, _ = is_cit_healthy(timeout=1.5)
    if ready:
        return True

    if not reachable:
        exe = find_cit_exe()
        if not exe:
            return False
        if not quiet:
            print("[*] Đang tự động đánh thức CIT Voice Studio (Offline AI) ở chế độ nền...")
        try:
            creation_flags = 0
            if sys.platform == "win32":
                creation_flags = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
            subprocess.Popen(
                [str(exe)],
                cwd=str(exe.parent),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
            )
        except Exception as e:
            if not quiet:
                print(f"[!] Không thể tự khởi chạy CIT Voice Studio: {e}")
            return False

    start = time.time()
    minimized_done = False
    while time.time() - start < timeout:
        reachable, ready, data = is_cit_healthy(timeout=1.5)
        if minimize and reachable and not minimized_done:
            _minimize_cit_window()
            minimized_done = True
        if ready:
            if minimize:
                time.sleep(0.5)
                _minimize_cit_window()
            if not quiet:
                engine_name = data.get("engine", "CIT Voice Studio")
                print(f"[✓] CIT Voice Studio đã sẵn sàng ({engine_name})!")
            return True
        time.sleep(1.5)

    return False


def open_cit_gui() -> bool:
    """Mở hoặc đưa cửa sổ CIT Voice Studio lên để giáo viên thu âm giọng mình."""
    reachable, _, _ = is_cit_healthy(timeout=1.0)
    if reachable:
        _focus_cit_window()
        return True
    exe = find_cit_exe()
    if not exe:
        return False
    creation_flags = 0x00000008 | 0x00000200 if sys.platform == "win32" else 0
    subprocess.Popen(
        [str(exe)],
        cwd=str(exe.parent),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creation_flags,
    )
    return True


# ─── CÀI ĐẶT TỰ ĐỘNG 1-CLICK CIT VOICE STUDIO ─────────────────────────────────
def get_latest_installer_url() -> tuple[str, str]:
    try:
        r = requests.get(CIT_GITHUB_LATEST_API, timeout=8)
        if r.status_code == 200:
            data = r.json()
            tag = data.get("tag_name", "1.0.6")
            for asset in data.get("assets", []):
                name = str(asset.get("name", ""))
                if name.lower().endswith("-win-x86_64.exe") or name.lower().endswith(".exe"):
                    return asset["browser_download_url"], tag
    except Exception:
        pass
    return CIT_FALLBACK_INSTALLER_URL, "1.0.6"


def install_cit_voice(silent: bool = False) -> bool:
    """Tải và cài đặt tự động CIT Voice Studio vào máy giáo viên (không cần quyền Admin)."""
    existing = find_cit_exe()
    if existing:
        print(f"[✓] CIT Voice Studio đã được cài đặt sẵn tại: {existing}")
        return True

    url, tag = get_latest_installer_url()
    print("=" * 68)
    print(f"  🎙️ CÀI ĐẶT TỰ ĐỘNG CIT VOICE STUDIO v{tag} (OFFLINE 100%)")
    print("=" * 68)
    print("[*] Đang tải bộ cài đặt chính thức (~350 MB, kèm sẵn 25 giọng & AI)...")
    print(f"    Nguồn: {url}")

    tmp_installer = Path(tempfile.gettempdir()) / f"CIT-Voice-Studio-v{tag}-win-x86_64.exe"
    try:
        with requests.get(url, stream=True, timeout=30) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("content-length", 0))
            downloaded = 0
            last_pct = -1
            with open(tmp_installer, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            pct = int(downloaded * 100 / total)
                            if pct != last_pct and pct % 5 == 0:
                                mb_done = downloaded / (1024 * 1024)
                                mb_tot = total / (1024 * 1024)
                                print(f"    -> Đang tải: {pct}% ({mb_done:.1f} / {mb_tot:.1f} MB)", flush=True)
                                last_pct = pct
    except Exception as e:
        print(f"[X] Lỗi tải bộ cài CIT Voice Studio: {e}")
        return False

    if not tmp_installer.exists() or tmp_installer.stat().st_size < 50 * 1024 * 1024:
        print("[X] File tải về không đầy đủ. Vui lòng kiểm tra lại kết nối mạng.")
        return False

    print("[*] Đang cài đặt vào máy (khoảng 20-40 giây, hoàn toàn tự động)...")
    args = [str(tmp_installer), "/VERYSILENT" if silent else "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
    try:
        res = subprocess.run(args, timeout=300)
        if res.returncode != 0:
            print(f"[!] Trình cài đặt trả về mã {res.returncode}")
    except Exception as e:
        print(f"[X] Lỗi khi chạy cài đặt: {e}")
        return False
    finally:
        try:
            tmp_installer.unlink(missing_ok=True)
        except Exception:
            pass

    exe = find_cit_exe()
    if exe:
        print(f"[✓] Cài đặt CIT Voice Studio thành công tại: {exe}")
        return True
    print("[!] Không tìm thấy file sau cài đặt. Vui lòng thử lại.")
    return False


# ─── DANH SÁCH GIỌNG ĐỌC & SINH ÂM THANH ──────────────────────────────────────
def get_cit_voices() -> list[dict]:
    """Lấy danh sách giọng từ CIT (đưa giọng nhân bản của Thầy/Cô lên đầu)."""
    try:
        r = requests.get(f"{CIT_BASE_URL}/voices", timeout=5)
        if r.status_code != 200:
            return []
        raw = r.json()
        items = raw if isinstance(raw, list) else raw.get("voices", [])
        voices = []
        for v in items:
            vid = str(v.get("id") or v.get("name") or "")
            if not vid:
                continue
            is_cloned = bool(v.get("isCloned") or v.get("is_cloned"))
            voices.append({
                "id": vid,
                "name": str(v.get("name") or vid),
                "gender": str(v.get("gender") or ""),
                "region": str(v.get("region") or ""),
                "description": str(v.get("description") or ("Giọng nhân bản của bạn" if is_cloned else "")),
                "engine": "cit",
                "is_cloned": is_cloned,
            })
        # Ưu tiên xếp Giọng Nhân Bản của Thầy/Cô lên trên cùng
        voices.sort(key=lambda x: (0 if x["is_cloned"] else 1))
        return voices
    except Exception:
        return []


def format_voice_label(v: dict) -> str:
    tag = "🌟 [GIỌNG CỦA BẠN]" if v.get("is_cloned") else (
        "☁️ [Online]" if v.get("engine") == "edge" else "🎙️ [Offline]"
    )
    g_map = {"male": "Nam", "female": "Nữ"}
    r_map = {"North": "Bắc", "South": "Nam", "Central": "Trung"}
    parts = []
    if v.get("gender") in g_map:
        parts.append(g_map[v["gender"]])
    if v.get("region") in r_map:
        parts.append(f"Miền {r_map[v['region']]}")
    desc = v.get("description", "").strip()
    meta = " · ".join(parts) if parts else desc
    if desc and meta and desc not in meta and not v.get("is_cloned"):
        meta = desc
    return f"{v['name']} {tag}" + (f" ({meta})" if meta else "")


def generate_cit_speech(text: str, voice_id: str, output_path: str, speed: float = 1.0, fmt: str = "mp3") -> bool:
    """Gọi CIT Voice Studio API tạo file âm thanh chất lượng cao."""
    payload = {
        "text": text,
        "voice_id": voice_id,
        "format": fmt,
        "speed": speed,
    }
    r = requests.post(f"{CIT_BASE_URL}/api/tts/generate", json=payload, timeout=180)
    if r.status_code == 200 and len(r.content) > 200:
        with open(output_path, "wb") as f:
            f.write(r.content)
        return True
    raise RuntimeError(f"CIT API lỗi {r.status_code}: {r.text[:200]}")


async def _generate_edge_async(text: str, voice_id: str, output_path: str):
    import edge_tts
    communicate = edge_tts.Communicate(text, voice_id, rate="+0%", volume="+0%")
    await communicate.save(output_path)


def generate_edge_speech(text: str, voice_id: str, output_path: str) -> bool:
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_generate_edge_async(text, voice_id, output_path))
    finally:
        loop.close()
    return os.path.exists(output_path) and os.path.getsize(output_path) > 0


# ─── NGHE THỬ GIỌNG ĐỌC QUA LOA MÁY TÍNH ──────────────────────────────────────
def generate_preview_bytes(voice_id: str, engine: str = "auto", sample_text: str = "") -> tuple[bytes, str]:
    """Sinh audio nghe thử, trả về (bytes, mime_type)."""
    text = (sample_text or DEFAULT_SAMPLE_TEXT).strip()
    is_default_text = (text == DEFAULT_SAMPLE_TEXT)

    if engine == "edge" or voice_id in ("vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"):
        tmp = Path(tempfile.gettempdir()) / f"preview_edge_{os.getpid()}.mp3"
        try:
            generate_edge_speech(text, voice_id, str(tmp))
            data = tmp.read_bytes()
            return data, "audio/mpeg"
        finally:
            tmp.unlink(missing_ok=True)

    # Dùng CIT Voice Studio
    if not ensure_cit_running(timeout=45, minimize=True, quiet=True):
        raise RuntimeError("CIT Voice Studio chưa chạy hoặc chưa được cài đặt.")

    # Nếu dùng câu mặc định và là giọng preset, thử /api/voices/preview cho cực nhanh (có cache)
    if is_default_text:
        try:
            r = requests.get(
                f"{CIT_BASE_URL}/api/voices/preview",
                params={"voice_id": voice_id},
                timeout=30,
            )
            if r.status_code == 200 and len(r.content) > 200:
                return r.content, "audio/wav"
        except Exception:
            pass

    # Fallback sang /api/tts/generate (hỗ trợ cả giọng nhân bản & câu thử tùy chỉnh!)
    r = requests.post(
        f"{CIT_BASE_URL}/api/tts/generate",
        json={"text": text, "voice_id": voice_id, "format": "wav", "speed": 1.0},
        timeout=60,
    )
    if r.status_code == 200 and len(r.content) > 200:
        return r.content, "audio/wav"
    raise RuntimeError(f"Không tạo được mẫu nghe thử ({r.status_code}): {r.text[:200]}")


def play_audio_file(audio_path: str):
    """Phát trực tiếp file WAV hoặc MP3 ra loa Windows (không mở cửa sổ ứng dụng ngoài)."""
    if sys.platform != "win32":
        return
    ext = os.path.splitext(audio_path)[1].lower()
    quoted = "'" + str(audio_path).replace("'", "''") + "'"
    if ext == ".wav":
        ps_cmd = f"(New-Object System.Media.SoundPlayer {quoted}).PlaySync()"
    else:
        ps_cmd = (
            "Add-Type -AssemblyName presentationCore; "
            "$p = New-Object System.Windows.Media.MediaPlayer; "
            f"$p.Open([Uri]{quoted}); "
            "$p.Play(); "
            "Start-Sleep -Milliseconds 400; "
            "while ($p.Position -lt $p.NaturalDuration.TimeSpan -and $p.NaturalDuration.HasTimeSpan) { Start-Sleep -Milliseconds 200 }; "
            "$p.Close()"
        )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
        capture_output=True,
        timeout=45,
    )


def preview_voice(voice_id: str, engine: str = "auto", sample_text: str = "", out_path: str = "") -> bool:
    try:
        if not out_path:
            print(f"    🔊 Đang tạo âm thanh nghe thử cho giọng '{voice_id}'...", flush=True)
        data, mime = generate_preview_bytes(voice_id, engine=engine, sample_text=sample_text)
        ext = ".mp3" if "mpeg" in mime else ".wav"
        if out_path:
            Path(out_path).parent.mkdir(parents=True, exist_ok=True)
            Path(out_path).write_bytes(data)
            return True
        tmp = Path(tempfile.gettempdir()) / f"cit_audition_{os.getpid()}{ext}"
        tmp.write_bytes(data)
        try:
            print("    ▶ Đang phát qua loa máy tính...", flush=True)
            play_audio_file(str(tmp))
        finally:
            tmp.unlink(missing_ok=True)
        return True
    except Exception as e:
        print(f"    [!] Không thể nghe thử giọng '{voice_id}': {e}")
        return False


def _normalize_region_from_voice(v: dict) -> str:
    """Xác định chuẩn vùng miền (North / Central / South) từ metadata và mô tả CIT."""
    desc = str(v.get("description") or "").lower()
    parts = [p.strip() for p in desc.split("·")]
    if len(parts) >= 2:
        reg_part = parts[1]
        if "trung" in reg_part:
            return "Central"
        if "nam" in reg_part:
            return "South"
        if "bắc" in reg_part or "bac" in reg_part:
            return "North"
    raw_reg = str(v.get("region") or "").strip().lower()
    if raw_reg in ("north", "bắc", "bac"):
        return "North"
    if raw_reg in ("central", "trung"):
        return "Central"
    if raw_reg in ("south", "nam"):
        return "South"
    return ""


def filter_voices(voices: list[dict], gender: str = "", region: str = "", include_edge: bool = True) -> list[dict]:
    """Lọc danh sách giọng theo giới tính (male/female) và vùng miền (North/Central/South)."""
    g_norm = gender.strip().lower()
    if g_norm in ("nữ", "nu", "f", "female"):
        g_norm = "female"
    elif g_norm in ("nam", "m", "male"):
        g_norm = "male"

    r_norm = region.strip().lower()
    if r_norm in ("bắc", "bac", "north", "mien bac", "miền bắc"):
        r_norm = "North"
    elif r_norm in ("trung", "central", "mien trung", "miền trung"):
        r_norm = "Central"
    elif r_norm in ("nam", "south", "mien nam", "miền nam"):
        r_norm = "South"

    out = []
    for v in voices:
        if not include_edge and v.get("engine") == "edge":
            continue
        if g_norm and str(v.get("gender", "")).lower() != g_norm:
            continue
        if r_norm and _normalize_region_from_voice(v) != r_norm:
            continue
        out.append(v)
    return out


def generate_preview_batch(
    voice_ids: list[str] | None = None,
    gender: str = "",
    region: str = "",
    sample_text: str = "",
    out_dir: str = "",
    limit: int = 8,
) -> list[dict]:
    """Xuất hàng loạt file MP3 nghe thử vào thư mục out_dir theo bộ lọc giới tính/vùng miền hoặc danh sách chỉ định."""
    import re
    text = (sample_text or DEFAULT_SAMPLE_TEXT).strip()
    ready = ensure_cit_running(timeout=45, minimize=True, quiet=True)
    all_v = (get_cit_voices() if ready else []) + EDGE_VOICES

    if voice_ids:
        want = {x.strip().lower(): x.strip() for x in voice_ids if x.strip()}
        selected = [v for v in all_v if v["id"].lower() in want or v["name"].lower() in want]
    else:
        selected = filter_voices(all_v, gender=gender, region=region, include_edge=(not ready))
        if not selected:
            selected = filter_voices(all_v, gender=gender, region=region, include_edge=True)

    selected = selected[:limit]
    target_dir = Path(out_dir) if out_dir else Path(tempfile.mkdtemp(prefix="cit_batch_"))
    target_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for idx, v in enumerate(selected, start=1):
        vid = v["id"]
        safe_name = re.sub(r"[^A-Za-z0-9_-]+", "_", vid.encode("ascii", "ignore").decode("ascii") or f"voice_{idx}").strip("_")
        # Giữ tên rõ ràng không dấu nếu muốn tương thích URL tối đa
        import unicodedata
        ascii_name = unicodedata.normalize("NFKD", vid.replace("Đ", "D").replace("đ", "d")).encode("ascii", "ignore").decode("ascii")
        ascii_name = re.sub(r"[^A-Za-z0-9]+", "_", ascii_name).strip("_") or safe_name
        mp3_path = target_dir / f"{idx:02d}_{ascii_name}.mp3"
        try:
            if v.get("engine") == "cit" and ready:
                generate_cit_speech(text, vid, str(mp3_path), speed=1.0, fmt="mp3")
            else:
                generate_edge_speech(text, vid, str(mp3_path))
            results.append({
                "index": idx,
                "id": vid,
                "name": v.get("name", vid),
                "gender": v.get("gender", ""),
                "region": _normalize_region_from_voice(v),
                "description": v.get("description", ""),
                "engine": v.get("engine", "cit"),
                "file": str(mp3_path),
            })
        except Exception as e:
            results.append({"index": idx, "id": vid, "error": str(e)})
    return results


def generate_preview_json(voice_ids: list[str], sample_text: str = "") -> list[dict]:
    """Sinh audio nghe thử dạng MP3 base64 cho danh sách giọng để nhúng trực tiếp vào khung chat Antigravity."""
    import base64
    text = (sample_text or DEFAULT_SAMPLE_TEXT).strip()
    ready = ensure_cit_running(timeout=45, minimize=True, quiet=True)
    cit_map = {v["id"]: v for v in (get_cit_voices() if ready else [])}
    results = []
    for vid in voice_ids:
        vid = vid.strip()
        if not vid:
            continue
        is_edge = vid in ("vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural")
        eng = "edge" if is_edge else "cit"
        meta = cit_map.get(vid, {})
        try:
            if eng == "cit" and ready:
                tmp_mp3 = Path(tempfile.gettempdir()) / f"cit_b64_{os.getpid()}.mp3"
                try:
                    generate_cit_speech(text, vid, str(tmp_mp3), speed=1.0, fmt="mp3")
                    raw = tmp_mp3.read_bytes()
                    mime = "audio/mpeg"
                finally:
                    tmp_mp3.unlink(missing_ok=True)
            else:
                raw, mime = generate_preview_bytes(vid, engine="edge" if is_edge else "auto", sample_text=text)
            b64 = base64.b64encode(raw).decode("ascii")
            results.append({
                "id": vid,
                "name": meta.get("name", vid),
                "description": meta.get("description", ""),
                "is_cloned": bool(meta.get("is_cloned", False)),
                "mime": mime,
                "data_uri": f"data:{mime};base64,{b64}",
            })
        except Exception as e:
            results.append({"id": vid, "error": str(e)})
    return results


# ─── GIAO DIỆN WEB NGHE THỬ & CHỌN GIỌNG TRỰC QUAN ────────────────────────────
WEB_UI_HTML = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Phòng Nghe Thử & Chọn Giọng Đọc AI — Thầy Nguyễn Văn Thiện</title>
<style>
  :root {
    --bg: #f1f5f9; --card: #ffffff; --primary: #0f766e; --primary-light: #ccfbf1;
    --accent: #2563eb; --gold: #d97706; --gold-bg: #fef3c7; --text: #0f172a; --muted: #64748b;
    --border: #e2e8f0;
  }
  * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); padding: 20px; }
  .container { max-width: 1080px; margin: 0 auto; }
  .header {
    background: linear-gradient(135deg, #0f766e, #115e59); color: white;
    padding: 22px 28px; border-radius: 16px; margin-bottom: 18px;
    box-shadow: 0 10px 25px -5px rgba(15,118,110,0.25);
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px;
  }
  .header h1 { margin: 0 0 6px 0; font-size: 22px; }
  .header p { margin: 0; opacity: 0.9; font-size: 14px; }
  .status-pill {
    background: rgba(255,255,255,0.18); padding: 8px 14px; border-radius: 999px;
    font-size: 13px; font-weight: 600; display: flex; align-items: center; gap: 8px;
  }
  .panel {
    background: var(--card); border-radius: 14px; padding: 18px 22px; margin-bottom: 16px;
    border: 1px solid var(--border); box-shadow: 0 2px 6px rgba(0,0,0,0.03);
  }
  .clone-banner {
    background: linear-gradient(135deg, #fffbeb, #fef3c7); border: 1.5px solid #f59e0b;
    border-radius: 14px; padding: 16px 22px; margin-bottom: 16px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;
  }
  .clone-banner h3 { margin: 0 0 4px 0; color: #92400e; font-size: 16px; }
  .clone-banner p { margin: 0; color: #78350f; font-size: 13.5px; line-height: 1.45; }
  .btn {
    border: none; border-radius: 10px; padding: 9px 15px; font-weight: 600; font-size: 13.5px;
    cursor: pointer; transition: all 0.15s; display: inline-flex; align-items: center; gap: 6px;
  }
  .btn:disabled { opacity: 0.55; cursor: wait; }
  .btn-primary { background: var(--primary); color: white; }
  .btn-primary:hover { background: #0d9488; }
  .btn-gold { background: #d97706; color: white; }
  .btn-gold:hover { background: #b45309; }
  .btn-outline { background: white; color: var(--text); border: 1.5px solid var(--border); }
  .btn-outline:hover { border-color: var(--primary); color: var(--primary); }
  .btn-selected { background: #16a34a; color: white; }
  .sample-box { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
  .sample-box input {
    flex: 1; min-width: 260px; padding: 10px 14px; border-radius: 10px;
    border: 1.5px solid var(--border); font-size: 14px;
  }
  .sample-box input:focus { outline: none; border-color: var(--primary); }
  .filters { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  .chip {
    padding: 6px 13px; border-radius: 999px; font-size: 13px; font-weight: 600;
    background: #f8fafc; border: 1px solid var(--border); cursor: pointer; color: #475569;
  }
  .chip.active { background: var(--primary); color: white; border-color: var(--primary); }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; }
  .card {
    background: var(--card); border: 1.5px solid var(--border); border-radius: 14px;
    padding: 16px; display: flex; flex-direction: column; justify-content: space-between;
    transition: transform 0.12s, box-shadow 0.12s;
  }
  .card:hover { transform: translateY(-2px); box-shadow: 0 8px 18px rgba(0,0,0,0.06); }
  .card.cloned { border-color: #f59e0b; background: #fffdf5; }
  .card.default-selected { border-color: #16a34a; box-shadow: 0 0 0 2px rgba(22,163,74,0.2); }
  .badge {
    display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11.5px;
    font-weight: 700; margin-bottom: 8px;
  }
  .badge-cloned { background: var(--gold-bg); color: #b45309; }
  .badge-cit { background: var(--primary-light); color: var(--primary); }
  .badge-edge { background: #dbeafe; color: #1d4ed8; }
  .card h4 { margin: 0 0 4px 0; font-size: 16px; }
  .card .meta { color: var(--muted); font-size: 13px; margin-bottom: 14px; }
  .card-actions { display: flex; gap: 8px; }
  .card-actions .btn { flex: 1; justify-content: center; padding: 8px 10px; font-size: 13px; }
  .toast {
    position: fixed; bottom: 22px; right: 22px; background: #0f172a; color: white;
    padding: 12px 18px; border-radius: 12px; font-size: 14px; font-weight: 600;
    box-shadow: 0 10px 25px rgba(0,0,0,0.2); display: none; z-index: 99;
  }
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <div>
      <h1>🎙️ Phòng Nghe Thử & Chọn Giọng Đọc AI</h1>
      <p>Nghe thử giọng phát thanh viên 3 miền hoặc dùng chính giọng nói của Thầy/Cô để lồng tiếng Slide & Video</p>
    </div>
    <div class="status-pill" id="citStatus">⏳ Đang kiểm tra CIT Voice Studio...</div>
  </div>

  <div class="clone-banner">
    <div>
      <h3>🌟 Muốn bài giảng đọc bằng CHÍNH GIỌNG THẬT CỦA THẦY/CÔ?</h3>
      <p>
        <b>Bước 1:</b> Bấm nút bên phải để mở cửa sổ CIT Voice Studio &rarr; Vào mục <b>Nhân bản giọng</b>.<br>
        <b>Bước 2:</b> Thu âm micro hoặc nạp file ghi âm <b>5–8 giây</b> của bạn &rarr; Đặt tên (VD: <i>Thầy Thiện</i>) &rarr; Lưu.<br>
        <b>Bước 3:</b> Quay lại đây bấm <b>🔄 Làm mới danh sách</b> là giọng của bạn sẽ hiện lên đầu tiên!
      </p>
    </div>
    <div style="display:flex; gap:8px; flex-wrap:wrap;">
      <button class="btn btn-gold" onclick="openCitApp()">🎙️ Mở CIT Thu Giọng Của Bạn</button>
      <button class="btn btn-outline" onclick="loadVoices()">🔄 Làm mới danh sách</button>
    </div>
  </div>

  <div class="panel">
    <div class="sample-box">
      <label for="sampleText" style="font-weight:700; font-size:14px;">📝 Câu đọc thử:</label>
      <input id="sampleText" type="text" value="Xin chào các em học sinh! Hôm nay thầy trò chúng ta cùng khám phá nội dung bài học mới nhé.">
      <span id="currentDefaultLabel" style="font-size:13px; font-weight:700; color:#16a34a;"></span>
    </div>
    <div class="filters">
      <button class="chip active" onclick="setFilter('all', this)">Tất cả giọng</button>
      <button class="chip" onclick="setFilter('cloned', this)">🌟 Giọng Của Tôi</button>
      <button class="chip" onclick="setFilter('female', this)">👩 Giọng Nữ</button>
      <button class="chip" onclick="setFilter('male', this)">👨 Giọng Nam</button>
      <button class="chip" onclick="setFilter('North', this)">Miền Bắc</button>
      <button class="chip" onclick="setFilter('Central', this)">Miền Trung</button>
      <button class="chip" onclick="setFilter('South', this)">Miền Nam</button>
      <button class="chip" onclick="setFilter('edge', this)">☁️ Edge-TTS</button>
    </div>
  </div>

  <div class="grid" id="voiceGrid"></div>
</div>

<audio id="player" style="display:none;"></audio>
<div class="toast" id="toast"></div>

<script>
let allVoices = [];
let defaultVoice = '';
let currentFilter = 'all';
let currentPlayingBtn = null;

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.style.display = 'block';
  setTimeout(() => t.style.display = 'none', 3200);
}

async function loadVoices() {
  const statusEl = document.getElementById('citStatus');
  statusEl.textContent = '⏳ Đang tải danh sách giọng...';
  try {
    const res = await fetch('/api/voices');
    const data = await res.json();
    allVoices = data.voices || [];
    defaultVoice = data.default_voice || '';
    if (data.cit_ready) {
      statusEl.textContent = '✅ CIT Voice Studio: Đang bật (Offline 48kHz)';
    } else if (data.cit_installed) {
      statusEl.textContent = '💤 CIT đã cài (sẽ tự bật khi bấm Nghe thử)';
    } else {
      statusEl.textContent = '☁️ Chưa cài CIT (đang hiện giọng Edge-TTS)';
    }
    updateDefaultLabel();
    renderGrid();
  } catch (e) {
    statusEl.textContent = '⚠️ Lỗi kết nối máy chủ cục bộ';
  }
}

function updateDefaultLabel() {
  const lbl = document.getElementById('currentDefaultLabel');
  lbl.textContent = defaultVoice ? `📌 Mặc định đang chọn: ${defaultVoice}` : '📌 Chưa ghim giọng mặc định';
}

function setFilter(f, btn) {
  currentFilter = f;
  document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
  btn.classList.add('active');
  renderGrid();
}

function renderGrid() {
  const grid = document.getElementById('voiceGrid');
  const filtered = allVoices.filter(v => {
    if (currentFilter === 'all') return true;
    if (currentFilter === 'cloned') return v.is_cloned;
    if (currentFilter === 'female') return v.gender === 'female';
    if (currentFilter === 'male') return v.gender === 'male';
    if (currentFilter === 'edge') return v.engine === 'edge';
    return v.region === currentFilter;
  });

  if (filtered.length === 0) {
    grid.innerHTML = '<div class="panel" style="grid-column:1/-1;text-align:center;color:#64748b;">Không có giọng nào trong mục này. Nếu chọn "Giọng Của Tôi", hãy bấm nút <b>Mở CIT Thu Giọng Của Bạn</b> ở trên để thu mẫu giọng 5 giây!</div>';
    return;
  }

  grid.innerHTML = filtered.map(v => {
    const isDef = (defaultVoice && defaultVoice === v.id);
    const badge = v.is_cloned
      ? '<span class="badge badge-cloned">🌟 GIỌNG NHÂN BẢN CỦA BẠN</span>'
      : (v.engine === 'edge'
          ? '<span class="badge badge-edge">☁️ Online Dự Phòng</span>'
          : '<span class="badge badge-cit">🎙️ CIT Offline 48kHz</span>');
    const safeId = encodeURIComponent(v.id);
    const gTxt = v.gender === 'female' ? 'Nữ' : (v.gender === 'male' ? 'Nam' : '');
    const rTxt = v.region === 'North' ? 'Miền Bắc' : (v.region === 'South' ? 'Miền Nam' : (v.region === 'Central' ? 'Miền Trung' : ''));
    const metaText = v.description || [gTxt, rTxt].filter(Boolean).join(' · ') || 'Giọng đọc tiếng Việt tự nhiên';
    return `
      <div class="card ${v.is_cloned ? 'cloned' : ''} ${isDef ? 'default-selected' : ''}">
        <div>
          ${badge}
          <h4>${v.name}</h4>
          <div class="meta">${metaText}</div>
        </div>
        <div class="card-actions">
          <button class="btn btn-outline" onclick="playPreview('${safeId}', '${v.engine}', this)">▶️ Nghe thử</button>
          <button class="btn ${isDef ? 'btn-selected' : 'btn-primary'}" onclick="selectDefault('${safeId}', '${v.engine}')">
            ${isDef ? '✅ Đang chọn' : '📌 Chọn giọng'}
          </button>
        </div>
      </div>
    `;
  }).join('');
}

async function playPreview(encId, engine, btn) {
  const voiceId = decodeURIComponent(encId);
  const text = document.getElementById('sampleText').value.trim();
  const audio = document.getElementById('player');
  if (currentPlayingBtn) {
    currentPlayingBtn.disabled = false;
    currentPlayingBtn.textContent = '▶️ Nghe thử';
  }
  currentPlayingBtn = btn;
  btn.disabled = true;
  btn.textContent = '⏳ Đang tạo...';
  try {
    const url = `/api/preview?voice=${encodeURIComponent(voiceId)}&engine=${encodeURIComponent(engine)}&text=${encodeURIComponent(text)}`;
    const resp = await fetch(url);
    if (!resp.ok) {
      const err = await resp.text();
      throw new Error(err);
    }
    const blob = await resp.blob();
    const objUrl = URL.createObjectURL(blob);
    audio.src = objUrl;
    btn.textContent = '🔊 Đang phát...';
    await audio.play();
    audio.onended = () => {
      btn.disabled = false;
      btn.textContent = '▶️ Nghe thử';
      URL.revokeObjectURL(objUrl);
    };
  } catch (e) {
    btn.disabled = false;
    btn.textContent = '▶️ Nghe thử';
    showToast('❌ Lỗi nghe thử: ' + e.message);
  }
}

async function selectDefault(encId, engine) {
  const voiceId = decodeURIComponent(encId);
  const resp = await fetch('/api/select', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({voice_id: voiceId, engine: engine})
  });
  if (resp.ok) {
    defaultVoice = voiceId;
    updateDefaultLabel();
    renderGrid();
    showToast(`✅ Đã lưu "${voiceId}" làm giọng lồng tiếng mặc định!`);
  }
}

async function openCitApp() {
  showToast('🎙️ Đang mở cửa sổ CIT Voice Studio...');
  const resp = await fetch('/api/open-cit', {method: 'POST'});
  const data = await resp.json();
  if (!data.ok) {
    showToast('⚠️ Máy chưa cài CIT Voice Studio. Hãy chạy file CAI_DAT_CIT_VOICE.bat!');
  }
}

loadVoices();
</script>
</body>
</html>
"""


class _AuditionHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, code: int, obj: dict):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            body = WEB_UI_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/voices":
            _, ready, _ = is_cit_healthy(timeout=1.0)
            cit_installed = find_cit_exe() is not None
            if not ready and cit_installed:
                # Tự động đánh thức nhẹ nhàng để lấy danh sách 25 giọng + giọng nhân bản
                ready = ensure_cit_running(timeout=30, minimize=True, quiet=True)
            cit_list = get_cit_voices() if ready else []
            prefs = load_voice_prefs()
            self._send_json(200, {
                "cit_ready": ready,
                "cit_installed": cit_installed,
                "default_voice": prefs.get("default_voice", ""),
                "voices": cit_list + EDGE_VOICES,
            })
            return

        if parsed.path == "/api/preview":
            qs = urllib.parse.parse_qs(parsed.query)
            voice_id = (qs.get("voice") or [""])[0]
            engine = (qs.get("engine") or ["auto"])[0]
            text = (qs.get("text") or [DEFAULT_SAMPLE_TEXT])[0]
            try:
                data, mime = generate_preview_bytes(voice_id, engine=engine, sample_text=text)
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except Exception as e:
                msg = str(e).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
            return

        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw = self.rfile.read(length) if length > 0 else b"{}"
        if parsed.path == "/api/select":
            data = json.loads(raw.decode("utf-8"))
            vid = str(data.get("voice_id", "")).strip()
            eng = str(data.get("engine", "auto")).strip()
            if not vid:
                self._send_json(400, {"ok": False, "error": "Thiếu voice_id"})
                return
            save_voice_prefs(vid, eng)
            self._send_json(200, {"ok": True, "default_voice": vid})
            return

        if parsed.path == "/api/open-cit":
            ok = open_cit_gui()
            self._send_json(200, {"ok": ok})
            return

        self.send_error(404)


def _find_free_port(preferred: int = 8765) -> int:
    for p in [preferred] + list(range(8766, 8799)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


def launch_web_audition_ui():
    """Khởi chạy Phòng Nghe Thử & Chọn Giọng Đọc AI trên trình duyệt."""
    port = _find_free_port()
    server = HTTPServer(("127.0.0.1", port), _AuditionHandler)
    url = f"http://127.0.0.1:{port}/"
    print("=" * 68)
    print("  🎧 PHÒNG NGHE THỬ & CHỌN GIỌNG ĐỌC AI ĐÃ MỞ TRÊN TRÌNH DUYỆT")
    print("=" * 68)
    print(f"  🔗 Đường dẫn: {url}")
    print("  • Bấm '▶️ Nghe thử' để nghe trực tiếp từng giọng trước khi chọn.")
    print("  • Bấm '📌 Chọn giọng' để lưu làm giọng mặc định cho mọi bài giảng.")
    print("  • Đóng cửa sổ này (hoặc nhấn Ctrl+C) sau khi Thầy/Cô đã chọn xong.")
    print("=" * 68)
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[✓] Đã đóng Phòng Nghe Thử Giọng Đọc.")
        server.server_close()


def interactive_voice_picker() -> tuple[str, str]:
    """
    Menu tương tác chọn giọng ngay trong Terminal/CMD (kèm nghe thử bằng lệnh 'nghe <số>').
    Trả về (voice_id, engine).
    """
    cit_ready = ensure_cit_running(timeout=45, minimize=True, quiet=False)
    cit_voices = get_cit_voices() if cit_ready else []
    combined = cit_voices + EDGE_VOICES
    prefs = load_voice_prefs()
    saved_voice = prefs.get("default_voice", "")

    def _print_menu():
        print("\n" + "─" * 68)
        print("  🎙️ DANH SÁCH GIỌNG ĐỌC AI KHẢ DỤNG")
        print("─" * 68)
        if saved_voice:
            print(f"  📌 Giọng ưa thích đã lưu: [{saved_voice}] (Nhấn Enter để dùng ngay)")
        for idx, v in enumerate(combined, start=1):
            mark = " ✅" if saved_voice and v["id"] == saved_voice else ""
            print(f"  [{idx:2d}] {format_voice_label(v)}{mark}")
        print("─" * 68)
        print("  💡 MẸO CHỌN GIỌNG:")
        print("     • Gõ số thứ tự (VD: 1) để CHỌN giọng đó.")
        print("     • Gõ 'nghe <số>' (VD: nghe 1) để NGHE THỬ giọng đó qua loa!")
        print("     • Gõ 'web' để mở Bảng Web Nghe Thử Trực Quan & Thu Âm Giọng Bạn.")
        print("─" * 68)

    _print_menu()
    while True:
        choice = input("\n👉 Nhập lựa chọn của Thầy/Cô: ").strip()
        if choice == "":
            if saved_voice:
                for v in combined:
                    if v["id"] == saved_voice:
                        return v["id"], v["engine"]
                return saved_voice, "cit"
            return combined[0]["id"], combined[0]["engine"]

        low = choice.lower()
        if low in ("web", "w", "ui"):
            print("[*] Đang mở Phòng Nghe Thử Web (bấm Ctrl+C hoặc quay lại khi chọn xong)...")
            # Mở trong tiến trình con hoặc nhắc sau khi chọn
            import threading
            srv = HTTPServer(("127.0.0.1", _find_free_port()), _AuditionHandler)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            webbrowser.open(f"http://127.0.0.1:{port}/")
            input("   ✅ Sau khi đã bấm 'Chọn giọng' trên web, nhấn Enter tại đây để tiếp tục...")
            srv.shutdown()
            srv.server_close()
            # Tải lại danh sách & giọng vừa chọn
            cit_voices = get_cit_voices() if is_cit_healthy(1.0)[1] else []
            combined = cit_voices + EDGE_VOICES
            new_pref = load_voice_prefs()
            if new_pref.get("default_voice"):
                sv = new_pref["default_voice"]
                eng = new_pref.get("engine", "auto")
                print(f"[✓] Đã nhận giọng vừa chọn trên Web: {sv}")
                return sv, eng
            _print_menu()
            continue

        if low.startswith("nghe ") or low.startswith("thu "):
            arg = choice.split(None, 1)[1].strip()
            if arg.isdigit() and 1 <= int(arg) <= len(combined):
                v = combined[int(arg) - 1]
                preview_voice(v["id"], engine=v["engine"])
            else:
                print("[!] Vui lòng nhập đúng số thứ tự cần nghe thử (VD: nghe 1).")
            continue

        if choice.isdigit() and 1 <= int(choice) <= len(combined):
            v = combined[int(choice) - 1]
            save_voice_prefs(v["id"], v["engine"])
            return v["id"], v["engine"]

        # Cho phép gõ trực tiếp tên giọng (VD: Hải Đăng, Thầy Thiện)
        for v in combined:
            if v["id"].lower() == low or v["name"].lower() == low:
                save_voice_prefs(v["id"], v["engine"])
                return v["id"], v["engine"]

        print("[!] Lựa chọn chưa hợp lệ. Gõ số thứ tự, 'nghe <số>', hoặc 'web'.")


def main():
    parser = argparse.ArgumentParser(description="Cầu nối CIT Voice Studio cho Slide & Video Bài Giảng")
    parser.add_argument("--check", action="store_true", help="Kiểm tra trạng thái cài đặt & máy chủ CIT")
    parser.add_argument("--install", action="store_true", help="Tải và cài đặt tự động CIT Voice Studio")
    parser.add_argument("--silent", action="store_true", help="Cài đặt không hiện hộp thoại")
    parser.add_argument("--wake", action="store_true", help="Tự động đánh thức CIT Voice Studio (Cách 3)")
    parser.add_argument("--list-voices", action="store_true", help="Liệt kê toàn bộ giọng đọc hiện có (có thể lọc bằng --gender, --region)")
    parser.add_argument("--gender", type=str, default="", help="Lọc giới tính: male (nam) / female (nữ)")
    parser.add_argument("--region", type=str, default="", help="Lọc vùng miền: North (Bắc) / Central (Trung) / South (Nam)")
    parser.add_argument("--preview", type=str, default="", help="Nghe thử một giọng đọc qua loa (hoặc xuất ra --out)")
    parser.add_argument("--preview-batch", action="store_true", help="Xuất hàng loạt file MP3 nghe thử theo --gender/--region vào --out-dir")
    parser.add_argument("--voices", type=str, default="", help="Danh sách giọng cụ thể (cách nhau dấu phẩy) cho --preview-batch")
    parser.add_argument("--out-dir", type=str, default="", help="Thư mục lưu file MP3 nghe thử cho --preview-batch")
    parser.add_argument("--limit", type=int, default=8, help="Số lượng giọng tối đa khi dùng --preview-batch")
    parser.add_argument("--out", type=str, default="", help="Đường dẫn lưu file audio/json khi nghe thử")
    parser.add_argument("--preview-json", type=str, default="", help="Xuất JSON base64 audio cho danh sách giọng (cách nhau dấu phẩy) để nhúng vào khung chat")
    parser.add_argument("--text", type=str, default="", help="Câu đọc mẫu khi nghe thử")
    parser.add_argument("--set-default", type=str, default="", help="Đặt giọng mặc định ưa thích")
    parser.add_argument("--web-ui", action="store_true", help="Mở Phòng Nghe Thử & Chọn Giọng trên trình duyệt")
    parser.add_argument("--open-cit", action="store_true", help="Mở giao diện CIT Voice Studio để thu giọng cá nhân")
    args = parser.parse_args()

    if args.install:
        ok = install_cit_voice(silent=args.silent)
        sys.exit(0 if ok else 1)

    if args.open_cit:
        if not open_cit_gui():
            print("[!] Máy chưa cài CIT Voice Studio. Hãy chạy với --install trước.")
            sys.exit(1)
        print("[✓] Đã mở cửa sổ CIT Voice Studio.")
        sys.exit(0)

    if args.wake:
        ok = ensure_cit_running(timeout=60, minimize=True, quiet=False)
        sys.exit(0 if ok else 1)

    if args.check:
        exe = find_cit_exe()
        reachable, ready, data = is_cit_healthy(timeout=1.5)
        prefs = load_voice_prefs()
        print(json.dumps({
            "installed": exe is not None,
            "exe_path": str(exe) if exe else None,
            "server_reachable": reachable,
            "server_ready": ready,
            "health": data,
            "saved_preference": prefs,
        }, ensure_ascii=False, indent=2))
        sys.exit(0)

    if args.set_default:
        save_voice_prefs(args.set_default.strip(), "auto")
        print(f"[✓] Đã lưu '{args.set_default.strip()}' làm giọng đọc mặc định.")
        sys.exit(0)

    if args.preview_json:
        v_list = [x.strip() for x in args.preview_json.split(",") if x.strip()]
        res = generate_preview_json(v_list, sample_text=args.text)
        out_txt = json.dumps(res, ensure_ascii=False)
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(out_txt, encoding="utf-8")
            print(f"[✓] Đã xuất dữ liệu nghe thử {len(res)} giọng tại: {args.out}")
        else:
            print(out_txt)
        sys.exit(0)

    if args.preview_batch:
        v_ids = [x.strip() for x in args.voices.split(",") if x.strip()] if args.voices else None
        res = generate_preview_batch(
            voice_ids=v_ids,
            gender=args.gender,
            region=args.region,
            sample_text=args.text,
            out_dir=args.out_dir,
            limit=args.limit,
        )
        print(json.dumps(res, ensure_ascii=False, indent=2))
        sys.exit(0)

    if args.preview:
        ok = preview_voice(args.preview, sample_text=args.text, out_path=args.out)
        if ok and args.out:
            print(f"[✓] Đã lưu file nghe thử tại: {args.out}")
        sys.exit(0 if ok else 1)

    if args.list_voices:
        ready = ensure_cit_running(timeout=45, minimize=True, quiet=True)
        voices = (get_cit_voices() if ready else []) + EDGE_VOICES
        if args.gender or args.region:
            voices = filter_voices(voices, gender=args.gender, region=args.region, include_edge=True)
        for idx, v in enumerate(voices, start=1):
            print(f"[{idx:2d}] {format_voice_label(v)} | id={v['id']}")
        sys.exit(0)

    if args.web_ui:
        launch_web_audition_ui()
        sys.exit(0)

    parser.print_help()


if __name__ == "__main__":
    main()
