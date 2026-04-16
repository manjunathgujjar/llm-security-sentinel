FROM python:3.13-slim

WORKDIR /app

COPY backend /app/backend

RUN pip install --no-cache-dir -r /app/backend/requirements.txt

ENV PYTHONPATH=/app

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]

