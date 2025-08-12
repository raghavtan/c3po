FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY c3po c3po
COPY sql sql
# The CMD will be set by the Helm chart based on whether it's a dispatcher, worker, or builder