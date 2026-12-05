FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY liaison/requirements.txt /app/requirements.txt
RUN pip install --upgrade pip && pip install -r /app/requirements.txt

COPY liaison/bot.py /app/bot.py

RUN groupadd -g 10001 liaison && \
    useradd -u 10001 -g 10001 -M -s /usr/sbin/nologin liaison && \
    mkdir -p /data && chown 10001:10001 /data

USER 10001:10001
EXPOSE 9108

CMD ["python", "/app/bot.py"]
