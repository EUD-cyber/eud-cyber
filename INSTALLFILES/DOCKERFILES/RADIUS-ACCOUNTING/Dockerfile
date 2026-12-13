FROM debian:bookworm-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends freeradius freeradius-utils ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /etc/freeradius/3.0/sites-enabled/inner-tunnel /etc/freeradius/3.0/mods-enabled/eap
# This accounting-only fixture has no Auth-Type EAP; disable the packaged EAP module.
COPY accounting /etc/freeradius/3.0/sites-enabled/default
COPY clients.conf /etc/freeradius/3.0/clients.conf
CMD ["freeradius", "-X"]
