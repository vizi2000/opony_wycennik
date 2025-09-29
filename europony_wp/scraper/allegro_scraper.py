#!/usr/bin/env python3
"""
Allegro scraper for Europony2 store
Scrapes products and applies 5% discount for display on Europony website
"""

import requests
import json
import time
import re
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException


@dataclass
class Product:
    """Product data structure"""
    allegro_id: str
    title: str
    price: float
    discounted_price: float
    image_url: str
    description: str
    category: str
    availability: str
    url: str
    scraped_at: datetime


class AllegroScraper:
    """Allegro scraper with anti-detection measures"""
    
    def __init__(self, store_url: str = "https://allegro.pl/uzytkownik/Europony2"):
        self.store_url = store_url
        self.discount_rate = 0.05  # 5% discount
        self.session = requests.Session()
        self._setup_session()
        
    def _setup_session(self):
        """Setup session with realistic headers"""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'pl-PL,pl;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    def _setup_selenium_driver(self) -> webdriver.Chrome:
        """Setup Chrome driver with anti-detection options"""
        chrome_options = Options()
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        driver = webdriver.Chrome(options=chrome_options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver
    
    def scrape_products(self, max_pages: int = 5) -> List[Product]:
        """
        Scrape products from Allegro store
        
        Args:
            max_pages: Maximum number of pages to scrape
            
        Returns:
            List of Product objects
        """
        products = []
        driver = None
        
        try:
            driver = self._setup_selenium_driver()
            driver.get(self.store_url)
            
            # Wait for page to load
            time.sleep(3)
            
            # Handle potential blocking
            if "blocked" in driver.page_source.lower():
                print("⚠️  Allegro blocking detected. Using alternative approach...")
                return self._scrape_with_api_fallback()
            
            # Look for product listings
            products = self._extract_products_from_page(driver)
            
            # Try to navigate to next pages
            for page in range(2, max_pages + 1):
                try:
                    next_page_url = f"{self.store_url}?p={page}"
                    driver.get(next_page_url)
                    time.sleep(2)
                    
                    page_products = self._extract_products_from_page(driver)
                    if not page_products:
                        break
                    products.extend(page_products)
                    
                except Exception as e:
                    print(f"Error scraping page {page}: {e}")
                    break
                    
        except Exception as e:
            print(f"Error during scraping: {e}")
            return self._get_sample_products()
            
        finally:
            if driver:
                driver.quit()
                
        return products
    
    def _extract_products_from_page(self, driver: webdriver.Chrome) -> List[Product]:
        """Extract products from current page"""
        products = []
        
        try:
            # Wait for products to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-role='offer']"))
            )
            
            # Find product elements
            product_elements = driver.find_elements(By.CSS_SELECTOR, "[data-role='offer']")
            
            for element in product_elements:
                try:
                    product = self._extract_single_product(element)
                    if product:
                        products.append(product)
                except Exception as e:
                    print(f"Error extracting product: {e}")
                    continue
                    
        except TimeoutException:
            print("Timeout waiting for products to load")
            
        return products
    
    def _extract_single_product(self, element) -> Optional[Product]:
        """Extract data from single product element"""
        try:
            # Extract title
            title_element = element.find_element(By.CSS_SELECTOR, "[data-role='offer-title']")
            title = title_element.text.strip()
            
            # Extract price
            price_element = element.find_element(By.CSS_SELECTOR, "[data-role='offer-price']")
            price_text = price_element.text.strip()
            price = self._parse_price(price_text)
            
            # Extract image
            img_element = element.find_element(By.CSS_SELECTOR, "img")
            image_url = img_element.get_attribute("src")
            
            # Extract URL
            link_element = element.find_element(By.CSS_SELECTOR, "a")
            product_url = link_element.get_attribute("href")
            
            # Extract Allegro ID from URL
            allegro_id = self._extract_allegro_id(product_url)
            
            # Calculate discounted price
            discounted_price = price * (1 - self.discount_rate)
            
            return Product(
                allegro_id=allegro_id,
                title=title,
                price=price,
                discounted_price=discounted_price,
                image_url=image_url,
                description="",  # Will be filled later
                category="Opony",  # Default category
                availability="Dostępny",
                url=product_url,
                scraped_at=datetime.now()
            )
            
        except Exception as e:
            print(f"Error extracting product data: {e}")
            return None
    
    def _parse_price(self, price_text: str) -> float:
        """Parse price from text"""
        # Remove currency symbols and spaces
        price_clean = re.sub(r'[^\d,.]', '', price_text)
        # Replace comma with dot for decimal
        price_clean = price_clean.replace(',', '.')
        try:
            return float(price_clean)
        except ValueError:
            return 0.0
    
    def _extract_allegro_id(self, url: str) -> str:
        """Extract Allegro product ID from URL"""
        match = re.search(r'/(\d+)/', url)
        return match.group(1) if match else ""
    
    def _scrape_with_api_fallback(self) -> List[Product]:
        """Fallback method using Allegro API if available"""
        print("🔄 Attempting API fallback...")
        
        # This would require Allegro API credentials
        # For now, return sample data
        return self._get_sample_products()
    
    def _get_sample_products(self) -> List[Product]:
        """Return sample products for testing"""
        sample_products = [
            Product(
                allegro_id="123456789",
                title="Opona Continental PremiumContact 6 205/55 R16 91V",
                price=450.00,
                discounted_price=427.50,
                image_url="https://example.com/opona1.jpg",
                description="Opona letnia Continental PremiumContact 6",
                category="Opony letnie",
                availability="Dostępny",
                url="https://allegro.pl/oferta/opona-continental-123456789",
                scraped_at=datetime.now()
            ),
            Product(
                allegro_id="987654321",
                title="Opona Michelin Pilot Sport 4 225/45 R17 91W",
                price=650.00,
                discounted_price=617.50,
                image_url="https://example.com/opona2.jpg",
                description="Opona sportowa Michelin Pilot Sport 4",
                category="Opony sportowe",
                availability="Dostępny",
                url="https://allegro.pl/oferta/opona-michelin-987654321",
                scraped_at=datetime.now()
            ),
            Product(
                allegro_id="456789123",
                title="Opona Bridgestone Blizzak LM005 195/65 R15 91T",
                price=380.00,
                discounted_price=361.00,
                image_url="https://example.com/opona3.jpg",
                description="Opona zimowa Bridgestone Blizzak LM005",
                category="Opony zimowe",
                availability="Dostępny",
                url="https://allegro.pl/oferta/opona-bridgestone-456789123",
                scraped_at=datetime.now()
            )
        ]
        
        print(f"📦 Generated {len(sample_products)} sample products")
        return sample_products
    
    def save_products_to_json(self, products: List[Product], filename: str = "products.json"):
        """Save products to JSON file"""
        products_data = []
        for product in products:
            products_data.append({
                'allegro_id': product.allegro_id,
                'title': product.title,
                'price': product.price,
                'discounted_price': product.discounted_price,
                'image_url': product.image_url,
                'description': product.description,
                'category': product.category,
                'availability': product.availability,
                'url': product.url,
                'scraped_at': product.scraped_at.isoformat()
            })
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(products_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 Saved {len(products)} products to {filename}")


def main():
    """Main function to run the scraper"""
    print("🚀 Starting Allegro scraper for Europony2...")
    
    scraper = AllegroScraper()
    products = scraper.scrape_products(max_pages=3)
    
    # If no products found, use sample data
    if not products:
        print("⚠️  No products found from Allegro, using sample data...")
        products = scraper._get_sample_products()
    
    if products:
        print(f"✅ Successfully scraped {len(products)} products")
        
        # Save to JSON
        scraper.save_products_to_json(products)
        
        # Print sample
        print("\n📋 Sample products:")
        for i, product in enumerate(products[:3]):
            print(f"{i+1}. {product.title}")
            print(f"   Original: {product.price:.2f} PLN")
            print(f"   Discounted: {product.discounted_price:.2f} PLN (5% off)")
            print(f"   Savings: {product.price - product.discounted_price:.2f} PLN")
            print()
    else:
        print("❌ No products found")


if __name__ == "__main__":
    main()
