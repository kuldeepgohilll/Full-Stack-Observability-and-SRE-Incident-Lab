FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY alert_sink alert_sink
COPY loadgen loadgen
ENV SERVICE=gateway PYTHONUNBUFFERED=1
EXPOSE 8000
# One image, three services: pick one with -e SERVICE=gateway|orders|inventory
CMD ["sh", "-c", "uvicorn app.${SERVICE}:app --host 0.0.0.0 --port 8000 --log-level warning"]
