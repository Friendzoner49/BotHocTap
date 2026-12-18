@echo off
cd /d "%~dp0"
echo Dong goi May tai TikTok (MayTaiTikTok.exe) de gui cho nguoi giup o Viet Nam...
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY set "PY=python"
if not exist ".venv-donggoi\Scripts\python.exe" (
  %PY% -m venv .venv-donggoi
  if errorlevel 1 goto loi
)
".venv-donggoi\Scripts\python.exe" -m pip install -q -U pip
".venv-donggoi\Scripts\python.exe" -m pip install -q -U -r requirements-tiktok.txt pyinstaller
if errorlevel 1 goto loi
".venv-donggoi\Scripts\python.exe" -X utf8 bot\dong_goi_may_tai.py %*
if errorlevel 1 goto loi
echo.
echo Gui file may_tai_dong_goi\MayTaiTikTok.zip cho nguoi giup (gui rieng, trong do co khoa cua bot).
pause
exit /b 0
:loi
echo Co loi, xem cac dong phia tren.
pause
exit /b 1
