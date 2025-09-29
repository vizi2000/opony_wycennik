#!/bin/bash
# Quick SSL Setup for Existing Europony Site
# This script adds SSL to an already running site

set -e

REMOTE_USER_HOST="vizi@borg.tools"
REMOTE_DIR="~/europony_wp"

echo "🔒 Adding SSL to existing Europony site..."

# Stop existing containers
echo "🛑 Stopping existing containers..."
ssh "$REMOTE_USER_HOST" "cd $REMOTE_DIR && docker compose down"

# Deploy SSL configuration
echo "📦 Deploying SSL configuration..."
cd "$(dirname "$0")/.."
bash scripts/deploy_europony.sh

echo ""
echo "🎉 SSL setup complete!"
echo "🔒 Your site is now available at: https://europony.borg.tools"
echo "🛒 Products: https://europony.borg.tools/produkty"
echo "⚙️  Admin: https://europony.borg.tools/wp-admin"
echo ""
echo "SSL certificate will auto-renew every 12 hours"
