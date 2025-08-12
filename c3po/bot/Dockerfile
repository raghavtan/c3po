FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY c3po c3po
COPY main.py .
COPY sql sql
EXPOSE 8000
CMD ["python", "main.py", "bot"]
