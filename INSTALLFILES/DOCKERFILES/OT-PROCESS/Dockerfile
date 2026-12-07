FROM python@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes -r requirements.txt
COPY server.py client.py hmi.py hmi.html hmi.js hmi.css ./
USER 10001:10001
EXPOSE 1502
CMD ["python", "-u", "server.py"]
