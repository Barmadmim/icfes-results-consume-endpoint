FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    tor \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN echo "SOCKSPort 9050" > /etc/tor/torrc && \
    echo "SOCKSPolicy accept 127.0.0.1" >> /etc/tor/torrc && \
    echo "SOCKSPolicy reject *" >> /etc/tor/torrc

EXPOSE 8000

CMD sh -c "tor & sleep 20 && uvicorn app.main:app --host 0.0.0.0 --port 8000"
