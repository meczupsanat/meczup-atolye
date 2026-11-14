@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 (
    python "%~dp0sunucu\atolye.py" --data-dir "%~dp0veri" %*
) else (
    py -3 "%~dp0sunucu\atolye.py" --data-dir "%~dp0veri" %*
)
