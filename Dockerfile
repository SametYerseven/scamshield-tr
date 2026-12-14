# ScamShield TR - API + web arayüzü
# Önce modeli eğitin (modeller/dolandiricilik_lr.joblib oluşmalı), sonra:
#   docker build -t scamshield-tr .
#   docker run -p 8000:8000 scamshield-tr
# Telegram botu için aynı imaj:
#   docker run -e TELEGRAM_TOKEN=... scamshield-tr python src/bot/telegram_bot.py
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY web/ web/
# Eğitilmiş modeller (repoda yok, yerelde eğitilip imaja eklenir). data/link/usom.csv varsa onu da ekleyin;
# yoksa USOM kontrolü API üzerinden yapılır.
COPY modeller/ modeller/

ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
