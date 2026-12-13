FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends freeradius freeradius-utils ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/freeradius/3.0/sites-enabled/inner-tunnel
COPY accounting /etc/freeradius/3.0/sites-enabled/default
COPY clients.conf /etc/freeradius/3.0/clients.conf
CMD ["freeradius", "-X"]
