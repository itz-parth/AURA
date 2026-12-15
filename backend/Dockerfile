# Pinned to the multi-arch digest of python:3.12-slim. Refresh with:
#   docker buildx imagetools inspect python:3.12-slim --format '{{json .Manifest.Digest}}'
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# Test image: includes dev dependencies and the test suite.
FROM base AS test

COPY requirements-dev.txt .
RUN pip install -r requirements-dev.txt

COPY . .

CMD ["python", "-m", "pytest", "-q"]

# Runtime image: application code only, no test tooling.
FROM base AS runtime

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app

RUN groupadd --gid 10001 app \
 && useradd --uid 10001 --gid 10001 --create-home --shell /usr/sbin/nologin app \
 && chown -R root:root /app \
 && chmod -R u=rwX,go=rX /app
USER 10001:10001

EXPOSE 8000
STOPSIGNAL SIGTERM

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD ["python", "-c", "import os,sys,urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/health', timeout=3).status==200 else 1)"]

# Render injects PORT (default 10000). Set RUN_MIGRATIONS=false when migrations
# are handled by Render's pre-deploy command instead.
CMD ["sh", "-c", "set -e; if [ \"${RUN_MIGRATIONS:-true}\" = \"true\" ]; then python -m alembic upgrade head; fi; exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers"]
