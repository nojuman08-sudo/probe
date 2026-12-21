FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates curl iproute2 procps && rm -rf /var/lib/apt/lists/*
COPY probe.sh /probe.sh
COPY serve.py /serve.py
ENV PORT=8080
EXPOSE 8080
CMD ["bash","/probe.sh"]
