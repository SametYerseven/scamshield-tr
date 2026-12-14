@echo off
rem ScamShield TR - Windows'ta web arayuzunu tek tikla baslatir.
rem Ilk calistirmada sanal ortam (.venv) kurulur ve paketler yuklenir (birkac dakika surebilir).
chcp 65001 >nul
cd /d "%~dp0"

rem Onceki basarisiz denemeden kalan yarim sanal ortami temizle
if exist .venv if not exist .venv\Scripts\python.exe rmdir /s /q .venv

if exist .venv\Scripts\python.exe goto paketler

rem Gercek bir Python bul (Microsoft Store'un sahte "python" kisayolu calismaz)
set "PY="
for %%K in (py python python3) do (
    if not defined PY (
        %%K -c "import sys; assert sys.version_info >= (3, 9)" >nul 2>nul && set "PY=%%K"
    )
)
if not defined PY (
    for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%USERPROFILE%\anaconda3" "%USERPROFILE%\miniconda3" "%ProgramFiles%\Python3*" "C:\Python3*") do (
        if not defined PY if exist "%%~D\python.exe" set "PY=%%~D\python.exe"
    )
)
if not defined PY (
    echo.
    echo Bilgisayarda Python bulunamadi.
    echo https://www.python.org/downloads/ adresinden Python 3.12 kurun.
    echo Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu isaretleyin, sonra bu dosyayi tekrar acin.
    echo.
    pause
    exit /b 1
)

echo Bulunan Python: %PY%
echo Sanal ortam kuruluyor...
"%PY%" -m venv .venv
if not exist .venv\Scripts\python.exe (
    echo Sanal ortam kurulamadi.
    pause
    exit /b 1
)

:paketler
echo Paketler kontrol ediliyor (ilk seferde birkac dakika surer)...
.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo Paketler yuklenemedi.
    pause
    exit /b 1
)

echo.
echo ScamShield TR calisiyor: http://127.0.0.1:8050   (kapatmak icin bu pencereyi kapatin)
start "" cmd /c "timeout /t 5 >nul & start http://127.0.0.1:8050"
.venv\Scripts\python.exe -m uvicorn src.api.main:app --port 8050
pause
