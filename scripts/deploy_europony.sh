#!/bin/zsh
set -euo pipefail

REMOTE_USER_HOST="vizi@borg.tools"
REMOTE_DIR="~/europony_wp"
LOCAL_DIR="$(cd "$(dirname "$0")"/.. && pwd)/europony_wp"

if [ ! -d "$LOCAL_DIR" ]; then
  echo "Local directory $LOCAL_DIR not found" >&2
  exit 1
fi

echo "Syncing WordPress stack to $REMOTE_USER_HOST:$REMOTE_DIR ..."
ssh "$REMOTE_USER_HOST" "mkdir -p $REMOTE_DIR/wp-content/themes && mkdir -p $REMOTE_DIR"

rsync -az --delete --no-times \
  "$LOCAL_DIR/docker-compose.yml" \
  "$LOCAL_DIR/docker-compose.prod.yml" \
  "$LOCAL_DIR/.env" \
  "$LOCAL_DIR/uploads.ini" \
  "$REMOTE_USER_HOST:$REMOTE_DIR/"

# Sync theme and any wp-content assets you add locally
rsync -az --delete --no-times "$LOCAL_DIR/wp-content/" "$REMOTE_USER_HOST:$REMOTE_DIR/wp-content/"

echo "Bringing up containers on remote..."
ssh "$REMOTE_USER_HOST" "cd $REMOTE_DIR && docker compose pull && docker compose up -d"

echo "If running for production domain, using port 80 as per docker-compose.prod.yml"
ssh "$REMOTE_USER_HOST" "cd $REMOTE_DIR && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d"

echo "Deployed. Configure DNS so europony.borg.tools points to the server."

