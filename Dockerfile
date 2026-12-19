# Container image for The Daily Byte news app
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install dependencies first so Docker can cache this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the project code
COPY . .

EXPOSE 8000

# Wait for MariaDB, apply migrations, load demo data, then start the server
CMD ["sh", "-c", "python manage.py wait_for_db && python manage.py migrate && python manage.py seed_demo && python manage.py runserver 0.0.0.0:8000"]
