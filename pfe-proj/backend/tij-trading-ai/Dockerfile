FROM python:3.11-slim
WORKDIR /app
# gcc required by some numeric/C-extension Python packages
RUN apt-get update && apt-get install -y --no-install-recommends gcc \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p data && mkdir -p /data
RUN useradd -r -u 1001 appuser \
    && chown -R appuser:appuser /app \
    && chown -R appuser:appuser /data
USER appuser
EXPOSE 8001
ENV PORT=8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
