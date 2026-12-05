@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul
title Phong Nghe Thu & Chon Giong Doc AI - Thay Thien

cd /d "%~dp0"

echo.
echo ====================================================================
echo   PHONG NGHE THU ^& CHON GIONG DOC AI (CHINH GIONG THAY/CO + 25 GIONG)
echo   Tac gia: Thay Nguyen Van Thien - THCS Ung Hoe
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
    echo     Vui long nhap dup file "1_CAI_DAT_MOI_TRUONG.bat" truoc.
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

"!PYTHON_EXE!" "%SCRIPT_FILE%" --web-ui
echo.
pause
