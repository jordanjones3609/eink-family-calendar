FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY render.py .

RUN useradd -r app && mkdir /data && chown app /data
USER app

ENV PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python", "render.py"]
