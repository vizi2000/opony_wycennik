<?php
/**
 * Simple Product Import Script
 * Run this directly in the browser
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

echo "<h1>Simple Product Import</h1>";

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

echo "<p>Found " . count($products) . " products to import</p>";

// Import each product
$imported = 0;
foreach ($products as $product) {
    // Create post data
    $post_data = array(
        'post_title'    => $product['title'],
        'post_content'  => $product['description'],
        'post_status'   => 'publish',
        'post_type'     => 'europony_product',
        'post_name'     => sanitize_title($product['title']),
    );
    
    // Insert the post
    $post_id = wp_insert_post($post_data);
    
    if ($post_id && !is_wp_error($post_id)) {
        // Add custom fields
        update_post_meta($post_id, '_europony_allegro_id', $product['allegro_id']);
        update_post_meta($post_id, '_europony_price', $product['price']);
        update_post_meta($post_id, '_europony_discounted_price', $product['discounted_price']);
        update_post_meta($post_id, '_europony_image_url', $product['image_url']);
        update_post_meta($post_id, '_europony_category', $product['category']);
        update_post_meta($post_id, '_europony_availability', $product['availability']);
        update_post_meta($post_id, '_europony_url', $product['url']);
        update_post_meta($post_id, '_europony_scraped_at', $product['scraped_at']);
        
        echo "<p>✅ Imported: " . esc_html($product['title']) . " (ID: $post_id)</p>";
        $imported++;
    } else {
        echo "<p>❌ Failed to import: " . esc_html($product['title']) . "</p>";
    }
}

echo "<h2>Import Complete!</h2>";
echo "<p>Successfully imported $imported products</p>";
echo "<p><a href='/wp-admin/edit.php?post_type=europony_product'>View Products in Admin</a></p>";
echo "<p><a href='/produkty'>View Products Page</a></p>";
