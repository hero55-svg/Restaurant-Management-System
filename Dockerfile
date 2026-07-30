# Use official lightweight Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install dependencies first for better Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the backend application files
COPY app.py .
COPY db.py .

# Expose the port gunicorn will listen on
EXPOSE 8000

# Start the Flask app with gunicorn (2 workers is fine for free tier RAM)
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "120", "app:app"]
