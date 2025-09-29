<?php
/**
 * Europony theme functions
 */

if (!defined('ABSPATH')) { exit; }

function europony_get_api_base() {
    $base = getenv('EUROPONY_API_BASE');
    if (!$base && defined('EUROPONY_API_BASE')) {
        $base = EUROPONY_API_BASE;
    }
    if (!$base) {
        $base = 'http://localhost:8000/api/v1';
    }
    return rtrim($base, '/');
}

function europony_enqueue_assets() {
    wp_enqueue_style('europony-style', get_stylesheet_uri(), [], '0.1.0');
    $inline = ".bg-anim{animation:floaty 20s ease-in-out infinite;}";
    wp_add_inline_style('europony-style', $inline);

    if (is_page_template('page-wycena.php')) {
        wp_enqueue_script(
            'europony-pricing',
            get_template_directory_uri() . '/assets/js/pricing.js',
            [],
            '0.1.0',
            true
        );

        wp_localize_script('europony-pricing', 'europonyPricing', [
            'apiBase' => europony_get_api_base(),
            'strings' => [
                'processing' => __('Przetwarzanie pliku…', 'europony'),
                'success' => __('Plik przetworzony pomyślnie.', 'europony'),
                'error' => __('Nie udało się przetworzyć pliku. Spróbuj ponownie.', 'europony'),
                'noFile' => __('Wybierz plik CSV przed wysłaniem.', 'europony'),
            ],
        ]);
    }
}
add_action('wp_enqueue_scripts', 'europony_enqueue_assets');

function europony_theme_setup() {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    register_nav_menus([
        'primary' => __('Primary Menu', 'europony'),
    ]);
}
add_action('after_setup_theme', 'europony_theme_setup');

function europony_is_authenticated(): bool {
    return isset($_COOKIE['europony_auth']) && $_COOKIE['europony_auth'] === '1';
}

function europony_require_auth() {
    if (!europony_is_authenticated()) {
        wp_safe_redirect(home_url('/'));
        exit;
    }
}

