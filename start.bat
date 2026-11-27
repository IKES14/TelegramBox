@echo off
chcp 65001 > nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
title TelegramBox
cd /d "%~dp0"
python telegram_box.py
pause
