@echo off
setlocal
if exist "%~dp0calisma-ortami\Scripts\python.exe" (
    "%~dp0calisma-ortami\Scripts\python.exe" "%~dp0sunucu\atolye.py" --data-dir "%~dp0veri" %*
    exit /b %errorlevel%
)
where py >nul 2>nul
if errorlevel 1 (
    python "%~dp0sunucu\atolye.py" --data-dir "%~dp0veri" %*
) else (
    py -3 "%~dp0sunucu\atolye.py" --data-dir "%~dp0veri" %*
)
