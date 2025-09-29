#!/bin/bash
# Europony Product Sync Script
# Installs dependencies and runs the scraper

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRAPER_DIR="$SCRIPT_DIR"

echo "🚀 Setting up Europony Product Sync..."

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is required but not installed."
    exit 1
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
cd "$SCRAPER_DIR"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment and install dependencies
source venv/bin/activate
pip install -r requirements.txt

# Install Chrome driver for Selenium
echo "🌐 Setting up Chrome driver..."
source venv/bin/activate
python -c "
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# This will download and setup ChromeDriver
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)
driver.quit()
print('Chrome driver installed successfully')
"

echo "✅ Setup complete!"
echo ""
echo "To run the scraper:"
echo "  cd $SCRAPER_DIR"
echo "  source venv/bin/activate"
echo "  python allegro_scraper.py"
echo ""
echo "The scraper will:"
echo "  - Scrape products from your Allegro store"
echo "  - Apply 5% discount to all prices"
echo "  - Save products to products.json"
echo "  - Ready for WordPress integration"
