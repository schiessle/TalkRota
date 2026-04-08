FROM python:3.12-slim

# Install cron and tini (clean process reaping)
RUN apt-get update \
    && apt-get install -y --no-install-recommends cron tini \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy application
COPY nextcloud_talk_message.py /app/nextcloud_talk_message.py

# Copy and install crontab
COPY crontab /etc/cron.d/nextcloud-talk
RUN chmod 0644 /etc/cron.d/nextcloud-talk \
    && crontab /etc/cron.d/nextcloud-talk

# Copy entrypoint
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# /data is the mount point for participants.json
VOLUME ["/data"]

ENTRYPOINT ["/usr/bin/tini", "--", "/entrypoint.sh"]
