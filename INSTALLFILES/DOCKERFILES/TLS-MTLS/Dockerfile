FROM httpd:2.4.72-trixie
RUN apt-get update \
 && apt-get install -y --no-install-recommends openssl \
 && rm -rf /var/lib/apt/lists/*
COPY httpd.conf /usr/local/apache2/conf/httpd.conf
COPY generate-certs.sh /opt/lab/generate-certs.sh
RUN chmod 755 /opt/lab/generate-certs.sh
