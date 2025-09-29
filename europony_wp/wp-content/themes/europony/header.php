<?php if (!defined('ABSPATH')) { exit; } ?><!doctype html>
<html <?php language_attributes(); ?>>
<head>
  <meta charset="<?php bloginfo('charset'); ?>" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
  <div class="liquid-bg"></div>
  <header class="container" role="banner">
    <nav class="glass" style="display:flex;align-items:center;justify-content:space-between;padding:14px 18px;margin-top:16px;">
      <a href="<?php echo esc_url(home_url('/')); ?>" style="display:flex;gap:10px;align-items:center;text-decoration:none;color:#e9eef7;">
        <svg width="28" height="28" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M4 12C4 7.582 7.582 4 12 4s8 3.582 8 8-3.582 8-8 8" stroke="#60a5fa" stroke-width="2" stroke-linecap="round"/><path d="M12 20a8 8 0 0 1-8-8" stroke="#34d399" stroke-width="2" stroke-linecap="round"/></svg>
        <strong style="font-size:18px;letter-spacing:.3px;">Europony</strong>
      </a>
      <div>
        <?php if (function_exists('wp_nav_menu')) {
          wp_nav_menu(['theme_location' => 'primary', 'container' => false, 'menu_class' => '', 'fallback_cb' => '__return_empty_string']);
        } ?>
      </div>
    </nav>
  </header>
  <main class="container" role="main">

