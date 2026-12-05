@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
title Cai Dat CIT Voice Studio Offline (Nhan Ban Giong Thay/Co)

cd /d "%~dp0"

echo.
echo ====================================================================
echo   CAI DAT 1-CLICK: CIT VOICE STUDIO (CHAY OFFLINE 100%%)
echo   - Ho tro nhan ban GIONG THAT CUA THAY/CO chi voi 5-8 giay thu am
echo   - Tang kem 25 giong phat thanh vien 3 mien Bac - Trung - Nam (48kHz)
echo ====================================================================
echo.

set "PYTHON_EXE="
python -c "import sys" >nul 2>&1 && set "PYTHON_EXE=python"
if not defined PYTHON_EXE py -c "import sys" >nul 2>&1 && set "PYTHON_EXE=py"
if not defined PYTHON_EXE (
    if exist "%LOCALAPPDATA%\Programs\Python" (
        for /f "delims=" %%D in ('dir /b /ad /o-n "%LOCALAPPDATA%\Programs\Python\Python3*" 2^>nul') do (
            if not defined PYTHON_EXE if exist "%LOCALAPPDATA%\Programs\Python\%%D\python.exe" set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\%%D\python.exe"
        )
    )
)
if not defined PYTHON_EXE (
    if exist "C:\Python3*" (
        for /f "delims=" %%D in ('dir /b /ad /o-n "C:\Python3*" 2^>nul') do (
            if not defined PYTHON_EXE if exist "C:\%%D\python.exe" set "PYTHON_EXE=C:\%%D\python.exe"
        )
    )
)

if not defined PYTHON_EXE (
    echo [!] Khong tim thay Python tren may tinh!
    echo     Vui long chay "1_CAI_DAT_MOI_TRUONG.bat" truoc.
    pause
    exit /b 1
)

set "SCRIPT_FILE="
if exist "%~dp0scripts\cit_voice_bridge.py" (
    set "SCRIPT_FILE=%~dp0scripts\cit_voice_bridge.py"
) else if exist "%USERPROFILE%\.gemini\config\skills\tao-slide-va-video-khoi-dong\scripts\cit_voice_bridge.py" (
    set "SCRIPT_FILE=%USERPROFILE%\.gemini\config\skills\tao-slide-va-video-khoi-dong\scripts\cit_voice_bridge.py"
) else if exist "%USERPROFILE%\.gemini\config\skills\tao-de-toan-tuong-tu\scripts\cit_voice_bridge.py" (
    set "SCRIPT_FILE=%USERPROFILE%\.gemini\config\skills\tao-de-toan-tuong-tu\scripts\cit_voice_bridge.py"
)

if not defined SCRIPT_FILE (
    echo [X] Khong tim thay script cit_voice_bridge.py!
    pause
    exit /b 1
)

"!PYTHON_EXE!" "%SCRIPT_FILE%" --install
echo.
pause
