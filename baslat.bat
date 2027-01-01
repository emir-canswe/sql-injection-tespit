@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ilk kurulum yapiliyor, birkac dakika surebilir...
  python -m venv .venv || goto hata
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto hata
)
echo Uygulama: http://127.0.0.1:8000   (kapatmak icin Ctrl+C)
if not "%1"=="--tarayici-acma" start "" /b cmd /c "ping -n 6 127.0.0.1 >nul & start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
goto :eof
:hata
echo Kurulum basarisiz. Python 3.12 kurulu mu?
rmdir /s /q .venv 2>nul
pause
