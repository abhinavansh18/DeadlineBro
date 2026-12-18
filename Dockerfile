FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DEADLINE_DB=/data/local.sqlite3
WORKDIR /app
RUN mkdir /data && chown 10001:10001 /data
COPY ml/__init__.py ml/annotate.py ml/crf.py ml/weights.json ./ml/
COPY hybrid.py bot.py everyday.py runtime.py workflow.py campus.py simulator.py model.py ./
USER 10001:10001

FROM base AS checks
COPY challenge.py test_*.py intent.json ./
WORKDIR /tmp
RUN python -m unittest discover -s /app && touch /tmp/verified

FROM base AS local
COPY --from=checks /tmp/verified /app/verified
CMD ["python","bot.py","--demo"]
