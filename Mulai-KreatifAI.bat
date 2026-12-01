@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 goto gagal
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements-user.txt
if errorlevel 1 goto gagal
if not exist ".env" (
    "%PY%" -c "from pathlib import Path; import secrets; Path('.env').write_text('DJANGO_SECRET_KEY='+secrets.token_urlsafe(50)+'\n',encoding='utf-8')"
    if errorlevel 1 goto gagal
)
"%PY%" manage.py migrate --noinput
if errorlevel 1 goto gagal
echo Buka http://127.0.0.1:8000/ di browser. Biarkan jendela ini terbuka.
"%PY%" manage.py runserver
if errorlevel 1 goto gagal
exit /b 0
:gagal
echo Periksa pesan di atas. Gunakan Python 3.12 atau 3.13.
pause
exit /b 1
