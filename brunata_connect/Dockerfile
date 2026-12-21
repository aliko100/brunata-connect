FROM python:3.12-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp CHROMIUM=/usr/bin/chromium
RUN apt-get update && apt-get install -y --no-install-recommends chromium ca-certificates fonts-liberation tzdata gosu \
    && rm -rf /var/lib/apt/lists/* && useradd --system --uid 10001 --home-dir /tmp brunata
WORKDIR /opt/brunata
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY --chmod=755 start.sh /start.sh
CMD ["/start.sh"]
