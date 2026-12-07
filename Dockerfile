FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# offline voices are downloaded (and checksum-checked) at build time instead of being stored in git
COPY scripts/fetch_voices.py scripts/fetch_voices.py
COPY voices voices
RUN python scripts/fetch_voices.py

COPY backend backend
COPY scripts/misreads.py scripts/misreads.py
COPY static static

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
