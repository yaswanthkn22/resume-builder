FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    AWS_LWA_PORT=8080

WORKDIR /app

# Install system dependencies (curl and glibc fonts)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    fontconfig \
    fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

# Add the official AWS Lambda Web Adapter (allows standard Uvicorn in Lambda)
COPY --from=public.ecr.aws/awsglabs/aws-lambda-adapter:0.8.4 /lambda-adapter /opt/extensions/lambda-adapter

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY src/ ./src/
COPY static/ ./static/
COPY prompts.json .
COPY main.py .

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]