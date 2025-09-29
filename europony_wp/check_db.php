<?php
/**
 * Check Database Products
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

echo "<h1>Database Products Check</h1>";

global $wpdb;
$table_name = $wpdb->prefix . 'europony_products';

// Check if table exists
$table_exists = $wpdb->get_var("SHOW TABLES LIKE '$table_name'");

if (!$table_exists) {
    echo "<p style='color: red;'>Table $table_name does not exist!</p>";
    exit;
}

echo "<p>✅ Table $table_name exists</p>";

// Get all products from the table
$products = $wpdb->get_results("SELECT * FROM $table_name ORDER BY id DESC");

if (empty($products)) {
    echo "<p style='color: orange;'>No products found in database table</p>";
} else {
    echo "<p>Found " . count($products) . " products in database:</p>";
    echo "<table border='1' style='border-collapse: collapse; width: 100%;'>";
    echo "<tr><th>ID</th><th>Allegro ID</th><th>Title</th><th>Price</th><th>Discounted Price</th><th>Category</th></tr>";
    
    foreach ($products as $product) {
        echo "<tr>";
        echo "<td>" . esc_html($product->id) . "</td>";
        echo "<td>" . esc_html($product->allegro_id) . "</td>";
        echo "<td>" . esc_html($product->title) . "</td>";
        echo "<td>" . esc_html($product->price) . " PLN</td>";
        echo "<td>" . esc_html($product->discounted_price) . " PLN</td>";
        echo "<td>" . esc_html($product->category) . "</td>";
        echo "</tr>";
    }
    echo "</table>";
}

// Also check WordPress posts
echo "<h2>WordPress Posts Check</h2>";
$wp_posts = $wpdb->get_results("SELECT ID, post_title, post_type FROM {$wpdb->posts} WHERE post_type = 'europony_product'");

if (empty($wp_posts)) {
    echo "<p style='color: orange;'>No WordPress posts with post_type 'europony_product' found</p>";
} else {
    echo "<p>Found " . count($wp_posts) . " WordPress posts:</p>";
    echo "<table border='1' style='border-collapse: collapse; width: 100%;'>";
    echo "<tr><th>ID</th><th>Title</th><th>Post Type</th></tr>";
    
    foreach ($wp_posts as $post) {
        echo "<tr>";
        echo "<td>" . esc_html($post->ID) . "</td>";
        echo "<td>" . esc_html($post->post_title) . "</td>";
        echo "<td>" . esc_html($post->post_type) . "</td>";
        echo "</tr>";
    }
    echo "</table>";
}
