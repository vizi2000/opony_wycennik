<?php if (!defined('ABSPATH')) { exit; }
get_header(); ?>

<section class="glass" style="padding:24px;">
  <h2>Europony</h2>
  <p>Wybierz stronę główną lub utwórz stronę z szablonem "Panel".</p>
  <div style="margin-top:12px;">
    <a class="btn" href="<?php echo esc_url(home_url('/')); ?>">Strona główna</a>
  </div>
</section>

<?php get_footer();

