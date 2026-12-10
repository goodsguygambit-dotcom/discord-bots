FROM node:20-bookworm-slim

WORKDIR /app

# Python 3.11 is required to run the supplied CPython 3.11 bytecode bot.
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv \
    && rm -rf /var/lib/apt/lists/*

COPY package.json ./
RUN npm install --omit=dev

COPY requirements.txt ./
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

ENV PYTHON_BIN=/opt/venv/bin/python
ENV NODE_ENV=production

COPY . .

# MinNu persistent storage is mounted at /app/data.
RUN mkdir -p /app/data

CMD ["npm", "start"]
