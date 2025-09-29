<?php
/**
 * Plugin Name: Europony Product Sync
 * Description: Syncs Allegro products with 5% discount and displays them on the website
 * Version: 1.0.0
 * Author: Europony
 */

if (!defined('ABSPATH')) {
    exit;
}

class EuroponyProductSync {
    
    private $table_name;
    
    public function __construct() {
        global $wpdb;
        $this->table_name = $wpdb->prefix . 'europony_products';
        
        add_action('init', [$this, 'init']);
        add_action('wp_enqueue_scripts', [$this, 'enqueue_scripts']);
        add_action('admin_menu', [$this, 'add_admin_menu']);
        add_action('wp_ajax_sync_products', [$this, 'ajax_sync_products']);
        add_action('wp_ajax_nopriv_sync_products', [$this, 'ajax_sync_products']);
        
        // Shortcode for displaying products
        add_shortcode('europony_products', [$this, 'display_products_shortcode']);
        
        // Create table on activation
        register_activation_hook(__FILE__, [$this, 'create_table']);
    }
    
    public function init() {
        // Initialize plugin
    }
    
    public function create_table() {
        global $wpdb;
        
        $charset_collate = $wpdb->get_charset_collate();
        
        $sql = "CREATE TABLE {$this->table_name} (
            id mediumint(9) NOT NULL AUTO_INCREMENT,
            allegro_id varchar(50) NOT NULL,
            title text NOT NULL,
            price decimal(10,2) NOT NULL,
            discounted_price decimal(10,2) NOT NULL,
            image_url varchar(500),
            description text,
            category varchar(100),
            availability varchar(50),
            allegro_url varchar(500),
            scraped_at datetime DEFAULT CURRENT_TIMESTAMP,
            updated_at datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            PRIMARY KEY (id),
            UNIQUE KEY allegro_id (allegro_id)
        ) $charset_collate;";
        
        require_once(ABSPATH . 'wp-admin/includes/upgrade.php');
        dbDelta($sql);
    }
    
    public function enqueue_scripts() {
        wp_enqueue_style('europony-products', plugin_dir_url(__FILE__) . 'assets/products.css', [], '1.0.0');
        wp_enqueue_script('europony-products', plugin_dir_url(__FILE__) . 'assets/products.js', ['jquery'], '1.0.0', true);
        
        wp_localize_script('europony-products', 'europony_ajax', [
            'ajax_url' => admin_url('admin-ajax.php'),
            'nonce' => wp_create_nonce('europony_nonce')
        ]);
    }
    
    public function add_admin_menu() {
        add_menu_page(
            'Europony Products',
            'Products',
            'manage_options',
            'europony-products',
            [$this, 'admin_page'],
            'dashicons-products',
            30
        );
    }
    
    public function admin_page() {
        $products = $this->get_products();
        ?>
        <div class="wrap">
            <h1>Europony Products</h1>
            
            <div class="europony-admin">
                <div class="sync-section">
                    <h2>Synchronizacja z Allegro</h2>
                    <button id="sync-products" class="button button-primary">
                        🔄 Synchronizuj produkty
                    </button>
                    <div id="sync-status" class="sync-status"></div>
                </div>
                
                <div class="products-stats">
                    <h2>Statystyki</h2>
                    <p>Łącznie produktów: <strong><?php echo count($products); ?></strong></p>
                    <p>Ostatnia synchronizacja: <strong><?php echo $this->get_last_sync_time(); ?></strong></p>
                </div>
                
                <div class="products-list">
                    <h2>Produkty (ostatnie 10)</h2>
                    <table class="wp-list-table widefat fixed striped">
                        <thead>
                            <tr>
                                <th>Obraz</th>
                                <th>Nazwa</th>
                                <th>Cena Allegro</th>
                                <th>Cena Europony</th>
                                <th>Oszczędność</th>
                                <th>Kategoria</th>
                            </tr>
                        </thead>
                        <tbody>
                            <?php foreach (array_slice($products, 0, 10) as $product): ?>
                            <tr>
                                <td>
                                    <?php if ($product->image_url): ?>
                                        <img src="<?php echo esc_url($product->image_url); ?>" 
                                             alt="<?php echo esc_attr($product->title); ?>" 
                                             style="width: 50px; height: 50px; object-fit: cover;">
                                    <?php endif; ?>
                                </td>
                                <td><?php echo esc_html($product->title); ?></td>
                                <td><?php echo number_format($product->price, 2); ?> PLN</td>
                                <td><strong><?php echo number_format($product->discounted_price, 2); ?> PLN</strong></td>
                                <td style="color: #28a745;">
                                    <?php echo number_format($product->price - $product->discounted_price, 2); ?> PLN
                                </td>
                                <td><?php echo esc_html($product->category); ?></td>
                            </tr>
                            <?php endforeach; ?>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
        
        <style>
        .europony-admin {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-top: 20px;
        }
        
        .sync-section, .products-stats {
            background: #fff;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        
        .products-list {
            grid-column: 1 / -1;
            background: #fff;
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 5px;
        }
        
        .sync-status {
            margin-top: 10px;
            padding: 10px;
            border-radius: 3px;
            display: none;
        }
        
        .sync-status.success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        
        .sync-status.error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        </style>
        
        <script>
        jQuery(document).ready(function($) {
            $('#sync-products').click(function() {
                var button = $(this);
                var status = $('#sync-status');
                
                button.prop('disabled', true).text('🔄 Synchronizuję...');
                status.hide();
                
                $.ajax({
                    url: europony_ajax.ajax_url,
                    type: 'POST',
                    data: {
                        action: 'sync_products',
                        nonce: europony_ajax.nonce
                    },
                    success: function(response) {
                        if (response.success) {
                            status.removeClass('error').addClass('success')
                                .html('✅ ' + response.data.message).show();
                            setTimeout(function() {
                                location.reload();
                            }, 2000);
                        } else {
                            status.removeClass('success').addClass('error')
                                .html('❌ ' + response.data.message).show();
                        }
                    },
                    error: function() {
                        status.removeClass('success').addClass('error')
                            .html('❌ Błąd podczas synchronizacji').show();
                    },
                    complete: function() {
                        button.prop('disabled', false).text('🔄 Synchronizuj produkty');
                    }
                });
            });
        });
        </script>
        <?php
    }
    
    public function ajax_sync_products() {
        check_ajax_referer('europony_nonce', 'nonce');
        
        if (!current_user_can('manage_options')) {
            wp_die('Unauthorized');
        }
        
        try {
            // Run Python scraper
            $scraper_path = plugin_dir_path(__FILE__) . '../scraper/allegro_scraper.py';
            $output = shell_exec("cd " . dirname($scraper_path) . " && python3 allegro_scraper.py 2>&1");
            
            if ($output === null) {
                throw new Exception('Nie można uruchomić scrapera');
            }
            
            // Load products from JSON
            $json_path = plugin_dir_path(__FILE__) . '../scraper/products.json';
            if (!file_exists($json_path)) {
                throw new Exception('Plik z produktami nie został znaleziony');
            }
            
            $products_data = json_decode(file_get_contents($json_path), true);
            if (!$products_data) {
                throw new Exception('Błąd podczas odczytu produktów');
            }
            
            // Save to database
            $saved_count = $this->save_products_to_db($products_data);
            
            wp_send_json_success([
                'message' => "Zapisano {$saved_count} produktów",
                'output' => $output
            ]);
            
        } catch (Exception $e) {
            wp_send_json_error([
                'message' => $e->getMessage()
            ]);
        }
    }
    
    private function save_products_to_db($products_data) {
        global $wpdb;
        
        $saved_count = 0;
        
        foreach ($products_data as $product_data) {
            $result = $wpdb->replace(
                $this->table_name,
                [
                    'allegro_id' => $product_data['allegro_id'],
                    'title' => $product_data['title'],
                    'price' => $product_data['price'],
                    'discounted_price' => $product_data['discounted_price'],
                    'image_url' => $product_data['image_url'],
                    'description' => $product_data['description'],
                    'category' => $product_data['category'],
                    'availability' => $product_data['availability'],
                    'allegro_url' => $product_data['url'],
                    'scraped_at' => $product_data['scraped_at']
                ],
                ['%s', '%s', '%f', '%f', '%s', '%s', '%s', '%s', '%s', '%s']
            );
            
            if ($result !== false) {
                $saved_count++;
            }
        }
        
        return $saved_count;
    }
    
    public function get_products($limit = null) {
        global $wpdb;
        
        $sql = "SELECT * FROM {$this->table_name} ORDER BY updated_at DESC";
        if ($limit) {
            $sql .= " LIMIT " . intval($limit);
        }
        
        return $wpdb->get_results($sql);
    }
    
    public function get_last_sync_time() {
        global $wpdb;
        
        $result = $wpdb->get_var("SELECT MAX(scraped_at) FROM {$this->table_name}");
        return $result ? date('Y-m-d H:i:s', strtotime($result)) : 'Nigdy';
    }
    
    public function display_products_shortcode($atts) {
        $atts = shortcode_atts([
            'limit' => 12,
            'category' => '',
            'layout' => 'grid'
        ], $atts);
        
        $products = $this->get_products($atts['limit']);
        
        if (empty($products)) {
            return '<p>Brak dostępnych produktów.</p>';
        }
        
        ob_start();
        ?>
        <div class="europony-products-container">
            <div class="europony-products-header">
                <h2>Nasze produkty - zawsze 5% taniej!</h2>
                <p>Wszystkie produkty z naszego Allegro dostępne tutaj z rabatem</p>
            </div>
            
            <div class="europony-products-grid">
                <?php foreach ($products as $product): ?>
                <div class="europony-product-card">
                    <div class="product-image">
                        <?php if ($product->image_url): ?>
                            <img src="<?php echo esc_url($product->image_url); ?>" 
                                 alt="<?php echo esc_attr($product->title); ?>"
                                 loading="lazy">
                        <?php endif; ?>
                        <div class="discount-badge">-5%</div>
                    </div>
                    
                    <div class="product-info">
                        <h3 class="product-title"><?php echo esc_html($product->title); ?></h3>
                        <div class="product-category"><?php echo esc_html($product->category); ?></div>
                        
                        <div class="product-pricing">
                            <div class="original-price"><?php echo number_format($product->price, 2); ?> PLN</div>
                            <div class="discounted-price"><?php echo number_format($product->discounted_price, 2); ?> PLN</div>
                            <div class="savings">Oszczędzasz: <?php echo number_format($product->price - $product->discounted_price, 2); ?> PLN</div>
                        </div>
                        
                        <div class="product-actions">
                            <a href="<?php echo esc_url($product->allegro_url); ?>" 
                               target="_blank" 
                               class="btn btn-primary">
                                Kup na Allegro
                            </a>
                        </div>
                    </div>
                </div>
                <?php endforeach; ?>
            </div>
        </div>
        <?php
        return ob_get_clean();
    }
}

// Initialize the plugin
new EuroponyProductSync();
