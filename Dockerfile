FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/reclaim
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 10001 reclaim
COPY . .
RUN mkdir -p private_media collected && chown -R reclaim:reclaim private_media collected
USER reclaim
EXPOSE 8000
CMD ["daphne","-b","0.0.0.0","-p","8000","config.asgi:application"]
