# API-only image. Build from the repository root so the activity result files
# and evidence are available:
#
#   docker build -f backend/Dockerfile -t bigdata-systems-api .
#   docker run --rm -p 8000:8000 bigdata-systems-api
#
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN python -m pip install --upgrade pip \
    && python -m pip install -r backend/requirements.txt

COPY backend backend
COPY Activity_1_Hive Activity_1_Hive
COPY Activity_2_Kafka Activity_2_Kafka
COPY Activity_3_Flink Activity_3_Flink
COPY Activity_4_MongoDB Activity_4_MongoDB
COPY Activity_5_Cloud_Analytics Activity_5_Cloud_Analytics
COPY evidence evidence

EXPOSE 8000
WORKDIR /app/backend

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
