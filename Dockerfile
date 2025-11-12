FROM python:3.12-slim

WORKDIR /app

COPY app/ ./
COPY db_config.py .

RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH=/app

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5001"]