<?php
/**
 * Import Products to Plugin Table
 */

// Load WordPress
require_once('wp-config.php');

if (!defined('ABSPATH')) {
    die('WordPress not loaded');
}

// Check if user is logged in
if (!is_user_logged_in()) {
    die('Please log in first');
}

echo "<h1>Import Products to Plugin Table</h1>";

global $wpdb;
$table_name = $wpdb->prefix . 'europony_products';

// Check if table exists
$table_exists = $wpdb->get_var("SHOW TABLES LIKE '$table_name'");

if (!$table_exists) {
    echo "<p style='color: red;'>Table $table_name does not exist!</p>";
    exit;
}

// Load products from JSON
$json_file = __DIR__ . '/products.json';
if (!file_exists($json_file)) {
    die("products.json not found at: $json_file");
}

$products_json = file_get_contents($json_file);
$products = json_decode($products_json, true);

if (!$products) {
    die("Failed to decode products.json");
}

echo "<p>Found " . count($products) . " products to import to plugin table</p>";

$imported = 0;
foreach ($products as $product) {
    // Check if product already exists
    $existing = $wpdb->get_row($wpdb->prepare(
        "SELECT id FROM $table_name WHERE allegro_id = %s",
        $product['allegro_id']
    ));
    
    if ($existing) {
        // Update existing product
        $result = $wpdb->update(
            $table_name,
            [
                'title' => $product['title'],
                'price' => $product['price'],
                'discounted_price' => $product['discounted_price'],
                'image_url' => $product['image_url'],
                'description' => $product['description'],
                'category' => $product['category'],
                'availability' => $product['availability'],
                'allegro_url' => $product['url'],
                'scraped_at' => $product['scraped_at'],
                'updated_at' => current_time('mysql')
            ],
            ['allegro_id' => $product['allegro_id']]
        );
        
        if ($result !== false) {
            echo "<p>✅ Updated: " . esc_html($product['title']) . "</p>";
            $imported++;
        } else {
            echo "<p>❌ Failed to update: " . esc_html($product['title']) . "</p>";
        }
    } else {
        // Insert new product
        $result = $wpdb->insert(
            $table_name,
            [
                'allegro_id' => $product['allegro_id'],
                'title' => $product['title'],
                'price' => $product['price'],
                'discounted_price' => $product['discounted_price'],
                'image_url' => $product['image_url'],
                'description' => $product['description'],
                'category' => $product['category'],
                'availability' => $product['availability'],
                'allegro_url' => $product['url'],
                'scraped_at' => $product['scraped_at'],
                'updated_at' => current_time('mysql')
            ]
        );
        
        if ($result !== false) {
            echo "<p>✅ Inserted: " . esc_html($product['title']) . "</p>";
            $imported++;
        } else {
            echo "<p>❌ Failed to insert: " . esc_html($product['title']) . " - " . $wpdb->last_error . "</p>";
        }
    }
}

echo "<h2>Import Complete!</h2>";
echo "<p>Successfully imported/updated $imported products to plugin table</p>";
echo "<p><a href='/produkty'>View Products Page</a></p>";
echo "<p><a href='/wp-admin/admin.php?page=europony-products'>View Plugin Admin</a></p>";
