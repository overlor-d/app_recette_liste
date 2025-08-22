FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# OS deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code
COPY app ./app
COPY wsgi.py .
COPY README.md .

RUN mkdir -p /app/uploads/ingredients /app/uploads/recipes /app/data

# Variables par défaut (peuvent être override via env_file)
ENV FLASK_ENV=production \
    SECRET_KEY=dev-not-secret \
    SQLALCHEMY_DATABASE_URI=sqlite:////app/data/app.db \
    UPLOAD_FOLDER=/app/uploads

# Lancement avec gunicorn
CMD ["gunicorn", "-b", "0.0.0.0:5000", "wsgi:app", "--workers", "3", "--timeout", "120"]
