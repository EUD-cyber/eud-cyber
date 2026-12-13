FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    frr tcpdump iproute2 iputils-ping curl dnsutils python3 openssl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY daemons /etc/frr/daemons
COPY start-router.sh /usr/local/bin/start-router
COPY background.py /usr/local/bin/background.py
RUN chmod 755 /usr/local/bin/start-router
CMD ["/usr/local/bin/start-router"]
