FROM python:3.12-slim
WORKDIR /tests
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY conftest.py test_app.py ./
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/functional.xml", "--html=/reports/functional-report.html", "--self-contained-html"]
