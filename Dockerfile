FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY scripts/models.py scripts/models.py
RUN python scripts/models.py
COPY data/gb.csv data/guidance.json data/
COPY app app
RUN mkdir -p data/cache && chown 65534:65534 data/cache
USER 65534:65534
EXPOSE 8765
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8765","--no-access-log","--ws-max-size","65536"]
