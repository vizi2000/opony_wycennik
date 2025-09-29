<?php
/** Template Name: Panel */
if (!defined('ABSPATH')) { exit; }

if (!function_exists('europony_is_authenticated')) { require_once get_stylesheet_directory() . '/functions.php'; }
if (!europony_is_authenticated()) {
    wp_safe_redirect(home_url('/'));
    exit;
}

get_header();
?>

<section class="glass" style="padding:24px;">
  <h2>Panel zarządzania (placeholder)</h2>
  <p>Po wdrożeniu backendu: upload, cenniki, kanały publikacji, porównania konkurencji.</p>
  <div style="margin-top:12px;">
    <a class="btn" href="<?php echo esc_url(home_url('/')); ?>">Wróć</a>
  </div>
</section>

<?php get_footer();

