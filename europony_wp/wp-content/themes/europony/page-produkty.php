<?php
/**
 * Template Name: Products Page
 * Displays products from Allegro with 5% discount
 */

if (!defined('ABSPATH')) { exit; }

get_header();
?>

<section class="products-hero">
  <div class="container">
    <div class="glass" style="padding: 40px; text-align: center;">
      <h1>Nasze produkty - zawsze 5% taniej!</h1>
      <p>Wszystkie produkty z naszego Allegro dostępne tutaj z rabatem. Bezpośrednie linki do zakupu.</p>
      
      <div class="products-stats">
        <div class="stats-item">
          <?php
          // Get product count from plugin
          global $wpdb;
          $table_name = $wpdb->prefix . 'europony_products';
          $product_count = $wpdb->get_var("SELECT COUNT(*) FROM $table_name");
          ?>
          <span class="stats-number"><?php echo $product_count ?: '0'; ?></span>
          <span class="stats-label">Produktów</span>
        </div>
        <div class="stats-item">
          <span class="stats-number">5%</span>
          <span class="stats-label">Rabat</span>
        </div>
        <div class="stats-item">
          <span class="stats-number">24h</span>
          <span class="stats-label">Aktualizacja</span>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="products-filters">
  <div class="container">
    <div class="glass" style="padding: 20px;">
      <div class="europony-products-filters">
        <div class="filter-group">
          <label for="product-search">Szukaj produktów</label>
          <input type="text" id="product-search" placeholder="Wpisz nazwę produktu...">
        </div>
        
        <div class="filter-group">
          <label for="category-filter">Kategoria</label>
          <select id="category-filter">
            <option value="">Wszystkie kategorie</option>
            <option value="letnie">Opony letnie</option>
            <option value="zimowe">Opony zimowe</option>
            <option value="sportowe">Opony sportowe</option>
            <option value="całoroczne">Opony całoroczne</option>
          </select>
        </div>
        
        <div class="filter-group">
          <label for="price-filter">Cena</label>
          <select id="price-filter">
            <option value="">Wszystkie ceny</option>
            <option value="0-200">Do 200 PLN</option>
            <option value="200-400">200-400 PLN</option>
            <option value="400-600">400-600 PLN</option>
            <option value="600-1000">600-1000 PLN</option>
            <option value="1000-9999">Powyżej 1000 PLN</option>
          </select>
        </div>
        
        <div class="filter-group">
          <label for="availability-filter">Dostępność</label>
          <select id="availability-filter">
            <option value="">Wszystkie</option>
            <option value="Dostępny">Dostępny</option>
            <option value="Na zamówienie">Na zamówienie</option>
          </select>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="products-content">
  <div class="container">
    <?php
    // Display products using the shortcode
    echo do_shortcode('[europony_products limit="20" layout="grid"]');
    ?>
  </div>
</section>

<section class="products-info">
  <div class="container">
    <div class="glass" style="padding: 30px;">
      <h2>Jak to działa?</h2>
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-top: 20px;">
        <div class="info-card">
          <h3>🔄 Automatyczna synchronizacja</h3>
          <p>Codziennie pobieramy produkty z naszego Allegro i aktualizujemy ceny z 5% rabatem.</p>
        </div>
        <div class="info-card">
          <h3>💰 Zawsze taniej</h3>
          <p>Wszystkie produkty są automatycznie przecenione o 5% w stosunku do cen Allegro.</p>
        </div>
        <div class="info-card">
          <h3>🛒 Bezpośredni zakup</h3>
          <p>Kliknij "Kup na Allegro" aby przejść bezpośrednio do naszego sklepu na Allegro.</p>
        </div>
        <div class="info-card">
          <h3>📱 Responsywny design</h3>
          <p>Sklep działa perfekcyjnie na wszystkich urządzeniach - telefon, tablet, komputer.</p>
        </div>
      </div>
    </div>
  </div>
</section>

<style>
.products-hero {
  margin-top: 20px;
}

.products-hero h1 {
  color: #e9eef7;
  font-size: 2.5rem;
  margin-bottom: 15px;
  font-weight: 300;
}

.products-hero p {
  color: #a8b2d1;
  font-size: 1.1rem;
  margin-bottom: 30px;
}

.products-stats {
  display: flex;
  justify-content: center;
  gap: 40px;
  margin-top: 30px;
}

.stats-item {
  text-align: center;
}

.stats-number {
  display: block;
  color: #4ecdc4;
  font-size: 2rem;
  font-weight: bold;
}

.stats-label {
  color: #a8b2d1;
  font-size: 0.9rem;
  margin-top: 5px;
}

.products-filters {
  margin-top: 30px;
}

.products-content {
  margin-top: 30px;
}

.products-info {
  margin-top: 50px;
}

.products-info h2 {
  color: #e9eef7;
  text-align: center;
  margin-bottom: 20px;
}

.info-card {
  background: rgba(255, 255, 255, 0.05);
  padding: 20px;
  border-radius: 10px;
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.info-card h3 {
  color: #4ecdc4;
  margin-bottom: 10px;
  font-size: 1.1rem;
}

.info-card p {
  color: #a8b2d1;
  line-height: 1.6;
}

@media (max-width: 768px) {
  .products-hero h1 {
    font-size: 2rem;
  }
  
  .products-stats {
    gap: 20px;
  }
  
  .stats-number {
    font-size: 1.5rem;
  }
  
  .europony-products-filters {
    flex-direction: column;
  }
}
</style>

<?php get_footer();
