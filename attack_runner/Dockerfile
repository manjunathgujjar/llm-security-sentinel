FROM python:3.13-slim

WORKDIR /app

COPY backend /app/backend
COPY attack_runner /app/attack_runner

RUN pip install --no-cache-dir -r /app/attack_runner/requirements.txt

ENV PYTHONPATH=/app

CMD ["uvicorn", "attack_runner.app:app", "--host", "0.0.0.0", "--port", "8100"]
