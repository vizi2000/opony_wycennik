#!/bin/bash
# SSL Setup Script for Europony
# This script sets up SSL certificates using Let's Encrypt

set -e

DOMAIN="europony.borg.tools"
EMAIL="admin@europony.borg.tools"  # Change this to your email
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "🔒 Setting up SSL for $DOMAIN..."

# Check if domain is accessible
echo "🌐 Checking if domain $DOMAIN is accessible..."
if ! curl -s --head "http://$DOMAIN" > /dev/null; then
    echo "❌ Domain $DOMAIN is not accessible. Please check DNS settings."
    exit 1
fi
echo "✅ Domain is accessible"

# Create necessary directories
echo "📁 Creating SSL directories..."
mkdir -p "$PROJECT_DIR/ssl"
mkdir -p "$PROJECT_DIR/certbot/www"
mkdir -p "$PROJECT_DIR/certbot/conf"

# Start nginx temporarily for certificate generation
echo "🚀 Starting temporary nginx for certificate generation..."
docker compose -f docker-compose.ssl.yml up -d nginx

# Wait for nginx to start
sleep 5

# Generate initial certificate
echo "🔐 Generating SSL certificate with Let's Encrypt..."
docker compose -f docker-compose.ssl.yml run --rm certbot certonly \
    --webroot \
    --webroot-path=/var/www/certbot \
    --email "$EMAIL" \
    --agree-tos \
    --no-eff-email \
    --force-renewal \
    -d "$DOMAIN"

# Check if certificate was generated
if [ ! -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then
    echo "❌ Certificate generation failed. Please check the logs."
    exit 1
fi

echo "✅ SSL certificate generated successfully!"

# Restart nginx with SSL
echo "🔄 Restarting nginx with SSL configuration..."
docker compose -f docker-compose.ssl.yml restart nginx

# Start WordPress
echo "🚀 Starting WordPress..."
docker compose -f docker-compose.ssl.yml up -d wordpress db

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Test HTTPS
echo "🧪 Testing HTTPS connection..."
if curl -s --head "https://$DOMAIN" > /dev/null; then
    echo "✅ HTTPS is working!"
    echo "🌐 Your site is now available at: https://$DOMAIN"
else
    echo "❌ HTTPS test failed. Please check the configuration."
fi

# Setup automatic renewal
echo "🔄 Setting up automatic certificate renewal..."
docker compose -f docker-compose.ssl.yml up -d certbot

echo ""
echo "🎉 SSL setup complete!"
echo "🌐 Your site is now available at: https://$DOMAIN"
echo "🔒 SSL certificate will auto-renew every 12 hours"
echo ""
echo "To check certificate status:"
echo "  docker compose -f docker-compose.ssl.yml logs certbot"
echo ""
echo "To renew certificate manually:"
echo "  docker compose -f docker-compose.ssl.yml run --rm certbot renew"
