# 브라우저(크로미움)가 들어 있는 Playwright 공식 이미지
FROM mcr.microsoft.com/playwright/python:v1.49.0-noble
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-noto-cjk fonts-noto-color-emoji \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --break-system-packages -r requirements.txt
COPY server.py .
ENV PORT=8080 PYTHONUNBUFFERED=1
CMD ["python3", "server.py"]
