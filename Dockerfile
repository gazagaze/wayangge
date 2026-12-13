FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl jq nmap dnsutils whois ripgrep netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e .
ENTRYPOINT ["darkcode"]