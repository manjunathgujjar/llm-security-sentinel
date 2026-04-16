FROM python:3.13-slim

WORKDIR /app

COPY vulnerable_target /app/vulnerable_target

RUN pip install --no-cache-dir -r /app/vulnerable_target/requirements.txt

ENV PYTHONPATH=/app

CMD ["uvicorn", "vulnerable_target.app:app", "--host", "0.0.0.0", "--port", "9000"]

