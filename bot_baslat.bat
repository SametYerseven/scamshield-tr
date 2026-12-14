@echo off
rem ScamShield TR - Telegram botunu bu bilgisayarda calistirir.
rem Once baslat.bat'i en az bir kez calistirin (sanal ortam ve paketler onunla kurulur).
rem Token ilk calistirmada sorulur ve .telegram_token dosyasina kaydedilir (bu dosya GitHub'a gitmez).
chcp 65001 >nul
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    echo Once baslat.bat dosyasini calistirin; paketler onunla kuruluyor.
    pause
    exit /b 1
)

if not defined TELEGRAM_TOKEN if exist .telegram_token set /p TELEGRAM_TOKEN=<.telegram_token
if not defined TELEGRAM_TOKEN (
    echo Telegram'da @BotFather'a /newbot yazip bot olusturun ve verdigi token'i asagiya yapistirin.
    echo ^(Ornek: 123456789:AAH...^)
    set /p TELEGRAM_TOKEN=Token:
)
if not defined TELEGRAM_TOKEN (
    echo Token girilmedi.
    pause
    exit /b 1
)
> .telegram_token echo %TELEGRAM_TOKEN%

echo.
echo Bot baslatiliyor. Telegram'da botunuzu acip /start yazin. Kapatmak icin bu pencereyi kapatin.
echo ^(Token yanlissa .telegram_token dosyasini silip tekrar calistirin.^)
echo.
.venv\Scripts\python.exe src\bot\telegram_bot.py
pause
