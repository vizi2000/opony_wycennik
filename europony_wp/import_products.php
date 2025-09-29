<?php
/**
 * Manual Product Importer for Europony
 * 
 * This script reads products from products.json and imports them into WordPress
 * as custom post types.
 */

// Load WordPress environment
require_once('wp-config.php');

if (!defined('ABSPATH')) {
    exit;
}

// Ensure user is logged in and has capabilities to manage options
if (!is_user_logged_in() || !current_user_can('manage_options')) {
    wp_die('You do not have sufficient permissions to access this page.');
}

echo "<h1>Europony Manual Product Importer</h1>";

$json_file = __DIR__ . '/products.json';

if (!file_exists($json_file)) {
    echo "<p style='color: red;'>Error: products.json not found at {$json_file}</p>";
    exit;
}

$products_json = file_get_contents($json_file);
$products_data = json_decode($products_json, true);

if (json_last_error() !== JSON_ERROR_NONE) {
    echo "<p style='color: red;'>Error decoding products.json: " . json_last_error_msg() . "</p>";
    exit;
}

if (empty($products_data)) {
    echo "<p>No products found in products.json to import.</p>";
    exit;
}

echo "<p>Found " . count($products_data) . " products in products.json. Importing...</p>";

$imported_count = 0;
foreach ($products_data as $product) {
    $allegro_id = $product['allegro_id'];
    
    // Check if product already exists
    $existing_product_id = get_page_by_path($allegro_id, OBJECT, 'europony_product');
    
    $post_data = [
        'post_title'    => sanitize_text_field($product['title']),
        'post_content'  => wp_kses_post($product['description']),
        'post_status'   => 'publish',
        'post_type'     => 'europony_product',
        'post_name'     => $allegro_id, // Use allegro_id as slug for uniqueness
    ];
    
    if ($existing_product_id) {
        // Update existing product
        $post_data['ID'] = $existing_product_id->ID;
        wp_update_post($post_data);
        $product_id = $existing_product_id->ID;
        echo "<p>Updated product: " . esc_html($product['title']) . " (ID: {$product_id})</p>";
    } else {
        // Insert new product
        $product_id = wp_insert_post($post_data);
        if (is_wp_error($product_id)) {
            echo "<p style='color: red;'>Error inserting product " . esc_html($product['title']) . ": " . $product_id->get_error_message() . "</p>";
            continue;
        }
        echo "<p>Inserted new product: " . esc_html($product['title']) . " (ID: {$product_id})</p>";
    }
    
    // Save custom fields
    update_post_meta($product_id, '_europony_allegro_id', $allegro_id);
    update_post_meta($product_id, '_europony_price', (float)$product['price']);
    update_post_meta($product_id, '_europony_discounted_price', (float)$product['discounted_price']);
    update_post_meta($product_id, '_europony_image_url', esc_url_raw($product['image_url']));
    update_post_meta($product_id, '_europony_category', sanitize_text_field($product['category']));
    update_post_meta($product_id, '_europony_availability', sanitize_text_field($product['availability']));
    update_post_meta($product_id, '_europony_url', esc_url_raw($product['url']));
    update_post_meta($product_id, '_europony_scraped_at', sanitize_text_field($product['scraped_at']));
    
    $imported_count++;
}

echo "<h2>Import complete!</h2>";
echo "<p>Successfully imported/updated {$imported_count} products.</p>";
echo "<p><a href='" . admin_url('edit.php?post_type=europony_product') . "'>View Products in Admin</a></p>";
echo "<p><a href='" . home_url('/produkty') . "'>View Products Page</a></p>";