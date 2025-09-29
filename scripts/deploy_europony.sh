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
  "$LOCAL_DIR/docker-compose.ssl.yml" \
  "$LOCAL_DIR/nginx.conf" \
  "$LOCAL_DIR/setup_ssl.sh" \
  "$LOCAL_DIR/.env" \
  "$LOCAL_DIR/uploads.ini" \
  "$REMOTE_USER_HOST:$REMOTE_DIR/"

# Sync theme and any wp-content assets you add locally
rsync -az --delete --no-times "$LOCAL_DIR/wp-content/" "$REMOTE_USER_HOST:$REMOTE_DIR/wp-content/"

# Sync scraper and setup
echo "Syncing Allegro scraper..."
rsync -az --delete --no-times "$LOCAL_DIR/scraper/" "$REMOTE_USER_HOST:$REMOTE_DIR/scraper/"

echo "Setting up scraper dependencies on remote server..."
ssh "$REMOTE_USER_HOST" "cd $REMOTE_DIR/scraper && chmod +x setup.sh && ./setup.sh"

echo "Setting up SSL on remote server..."
ssh "$REMOTE_USER_HOST" "cd $REMOTE_DIR && chmod +x setup_ssl.sh && ./setup_ssl.sh"

echo "✅ Deployment complete!"
echo "🔒 Website: https://europony.borg.tools"
echo "🛒 Products: https://europony.borg.tools/produkty"
echo "⚙️  Admin: https://europony.borg.tools/wp-admin"
echo ""
echo "To sync products from Allegro:"
echo "  ssh $REMOTE_USER_HOST 'cd $REMOTE_DIR/scraper && python3 allegro_scraper.py'"

