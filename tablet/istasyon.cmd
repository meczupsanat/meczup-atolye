@echo off
rem Meczup Atolye MP4 istasyonu (Windows). Ilk acilista adres ve kod sorar, sonra her oturumda kendiliginden baslar.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3 mp4_istasyonu.py %*) else (python mp4_istasyonu.py %*)
pause
