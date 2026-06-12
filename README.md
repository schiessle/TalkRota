# Nextcloud Talk Bot

A Docker-based bot that automatically sends a weekly message to a Nextcloud Talk room, mentioning participants in rotation. Users who have an active out-of-office entry covering the current week are automatically skipped.

## How it works

Every Thursday at 08:00 UTC the bot:

1. Reads `participants.json` to find the next participant in the rotation
2. Checks the Nextcloud out-of-office API for that participant
3. If the participant is absent (OOO covers Friday of the current week), it moves to the next one
4. Sends a message to the configured Talk room mentioning the first available participant
5. Saves the updated rotation index back to `participants.json`


```
call the script
  │
  ▼
last_index + 1 → Candidate A
  │
  ├─ is the user out-of-office until Friday or longer? → Yes → pick next user, candidate B
  │                                        │
  │                           is the user out-of-office until Friday or longer? → Yes → ...
  │
  └─ No → send message with @mention, last_index stored
```

---

## Prerequisites

- Docker and Docker Compose installed on the host
- A Nextcloud instance with the Talk app enabled
- A Nextcloud **app token** for authentication (recommended over a real password)

### Creating an app token

1. Log in to Nextcloud
2. Go to **Settings → Security → App passwords**
3. Enter a name (e.g. `talk-bot`) and click **Create new app password**
4. Go to the "..." menu of the generated app password and disable file access for security reasons
4. Copy the generated token — you will need it for the `NEXTCLOUD_PASSWORD` variable

### Finding the Talk room token

Open the Talk room in your browser. The token is the last part of the URL:

```
https://your-nextcloud.example.com/call/abc123xyz
                                        ^^^^^^^^^^
                                        this is the room token
```

---

## Setup

### 1. Clone or copy the files

Make sure the following files are all in the same directory:

```
.
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── .gitignore
├── crontab
├── entrypoint.sh
├── requirements.txt
├── nextcloud_talk_message.py
└── participants.json
```

### 2. Configure environment variables

Copy the example file and fill in your values:

```bash
cp .env.example .env
```

Then edit `.env`:

```env
NEXTCLOUD_URL=https://your-nextcloud.example.com
NEXTCLOUD_USERNAME=your-username
NEXTCLOUD_PASSWORD=your-app-token
NEXTCLOUD_ROOM_TOKEN=abc123xyz
```

> ⚠️ Never commit `.env` to version control. It is already listed in `.gitignore`.

### 3. Configure participants

Copy `participants.example.json` to `participants.json` and replace the example usernames with the actual Nextcloud usernames of your participants:

```json
{
  "last_index": -1,
  "participants": [
    "alice",
    "bob",
    "charlie",
    "diana"
  ]
}
```

The usernames must match exactly (case-sensitive) as they appear in Nextcloud.  
`last_index` tracks the rotation and is updated automatically — do not edit it manually.

### 4. Build and start the container

```bash
docker compose up -d --build
```

The container will start and the cron job will run automatically every Wednesday at 09:00.

---

## Viewing logs

```bash
docker logs nextcloud-talk-bot
```

Or follow live:

```bash
docker logs -f nextcloud-talk-bot
```

Example output:

```
[INFO] Nextcloud Talk cron container started.
[INFO] Job will run every Wednesday at 09:00.
[OOO] 'alice' is absent (2026-04-01 – 2026-04-10) – skipping.
[OK] Message sent: 👋 @bob you're up today!
```

If all participants are absent:

```
[ERROR] All participants are absent – no message sent.
```

---

## Managing participants

`participants.json` is mounted from the host into the container. You can edit it at any time without restarting the container — the next cron execution will pick up the changes automatically.

**Adding a participant:** add their username to the `participants` array.  
**Removing a participant:** remove their username from the array. If `last_index` now points beyond the end of the list it will automatically wrap around on the next run.  
**Changing the order:** reorder the usernames freely. The rotation continues from `last_index`.

---

## Optional configuration

The message text can be customized by adding `NEXTCLOUD_MESSAGE` to your `.env` file:

```env
NEXTCLOUD_MESSAGE=👋 {mention} it's your turn for the weekly sync!
```

Available placeholders:

| Placeholder | Description |
| --- | --- |
| `{mention}` | The `@username` of the selected participant |

---

## Stopping and removing the container

```bash
# Stop the container
docker compose down

# Stop and remove the image as well
docker compose down --rmi local
```
