FROM golang:1.22-bookworm AS tools
ENV CGO_ENABLED=0 GOBIN=/out
RUN mkdir -p /out && go install -v \
    github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest \
    github.com/projectdiscovery/naabu/v2/cmd/naabu@latest \
    github.com/hahwul/dalfox/v2@latest \
    github.com/lc/subjack@latest \
    github.com/tomnomnom/hakrawler@latest

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl jq nmap dnsutils whois ripgrep netcat-openbsd ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=tools /out/ /usr/local/bin/
RUN mkdir -p /tmp/delen/bx /tmp/delen/loot
WORKDIR /app
COPY pyproject.toml README.md ./
COPY darkcode ./darkcode
COPY AGENTS.md memory.md ./
COPY scripts ./scripts
COPY darkcode/tool-router.yaml ./darkcode/tool-router.yaml
RUN pip install -e .
ENTRYPOINT ["darkcode"]
CMD ["--help"]
