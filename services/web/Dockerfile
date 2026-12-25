# Small official Python image
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1

# Install dependencies first: Docker reuses this layer when only our code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The Jenkins build number is passed in and stored in the image
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

# Do not run as root inside the container
RUN useradd --system --uid 10001 appuser
USER 10001

EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "64", "--timeout", "120", "wsgi:app"]
