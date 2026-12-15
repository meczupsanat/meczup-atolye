@echo off
rem Meczup Atolye (Windows). Cift tikla: ilk acilista kurar, sonra Atolye'yi tarayicida acar.
setlocal
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
  echo Python 3.10 veya ustu bulunamadi.
  echo python.org/downloads adresinden Python'u kur. Kurulumda "Add python.exe to PATH" kutusunu isaretle.
  echo Sonra bu dosyayi yeniden ac.
  pause
  exit /b 1
)
%PY% kurulum.py --baslat --ac
if errorlevel 1 pause
