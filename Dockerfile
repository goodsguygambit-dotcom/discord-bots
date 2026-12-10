
FROM node:20-bookworm-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3.11 python3.11-venv \
    && rm -rf /var/lib/apt/lists/*

COPY package.json ./
RUN npm install --omit=dev

COPY requirements.txt ./
RUN python3.11 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

ENV PYTHON_BIN=/opt/venv/bin/python
ENV DATA_DIR=/app/data
ENV NODE_ENV=production

COPY . .

RUN mkdir -p /app/data

CMD ["npm", "start"]
