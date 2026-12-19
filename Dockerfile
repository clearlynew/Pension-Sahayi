FROM python:3.15-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

COPY requirements.txt .
# patient on slow connections: a big package on a weak network is retried instead of failing the whole build
RUN pip install --retries 10 --timeout 120 -r requirements.txt

# offline voices are downloaded (and checksum-checked) at build time instead of being stored in git
COPY scripts/fetch_voices.py scripts/fetch_voices.py
COPY voices voices
RUN python scripts/fetch_voices.py

COPY backend backend
COPY scripts/misreads.py scripts/misreads.py
COPY static static
COPY mockportal mockportal

# the app runs as an unprivileged user; the entrypoint hands it the data folder (the database lives there), then drops root
RUN useradd --system --uid 10001 --user-group --create-home --home-dir /home/app app && mkdir -p /app/data && chown app:app /app/data
COPY scripts/entrypoint.sh /usr/local/bin/entrypoint.sh
ENTRYPOINT ["entrypoint.sh"]

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
