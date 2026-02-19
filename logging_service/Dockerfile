FROM python:3.9-slim

WORKDIR /app
RUN pip install fastapi uvicorn httpx
COPY main.py .
CMD ["python", "main.py"]