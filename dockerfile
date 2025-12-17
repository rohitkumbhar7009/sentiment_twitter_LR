# Use official Python 3.11 slim image
FROM python:3.11-slim

# Set work directory
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Expose Flask port
EXPOSE 5000

# Run the API using Gunicorn for production
CMD ["gunicorn", "-k", "gthread", "-b", "0.0.0.0:5000", "scripts.app:app", "--workers", "2", "--threads", "2"]

























































# # ---- Base image ----
# FROM python:3.11-slim

# # ---- Set working directory ----
# WORKDIR /app

# # ---- Install system dependencies ----
# RUN apt-get update && apt-get install -y \
#     build-essential \
#     && rm -rf /var/lib/apt/lists/*

# # ---- Copy requirements first (cache optimization) ----
# COPY requirements.txt .

# # ---- Install Python dependencies ----
# RUN pip install --no-cache-dir -r requirements.txt

# # ---- Copy project files ----
# COPY . .

# # ---- Expose Flask port ----
# EXPOSE 5000


# # # ---- Run Flask app ----
# # CMD ["python", "scripts/app.py"]

# # ---- Run Flask app ----
# CMD ["gunicorn", "-b", "0.0.0.0:5000", "scripts.app:app"]   


# # https://hub.docker.com/r/rohitkumbhar7009/twitter-sentiment-production-server-api



