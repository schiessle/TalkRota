#!/bin/sh
set -e

# Cron does not inherit Docker environment variables.
# We write them to /etc/environment so the crontab can source them.
printenv | grep -E '^(NEXTCLOUD_|PARTICIPANTS_FILE)' > /etc/environment

# Ensure the participants file exists and is accessible
if [ ! -f "${PARTICIPANTS_FILE:-/data/participants.json}" ]; then
    echo "[WARN] participants.json not found at ${PARTICIPANTS_FILE:-/data/participants.json}"
    echo "[WARN] Make sure to mount it before the cron job runs."
fi

echo "[INFO] Nextcloud Talk cron container started."
echo "[INFO] Job will run every Wednesday at 08:00 UTC."

# Run cron in the foreground (PID 1 via tini)
exec cron -f
