<?php
/** Front Page template: Landing + Login gate */
if (!defined('ABSPATH')) { exit; }

$error = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST' && isset($_POST['europony_login'])) {
    $username = isset($_POST['username']) ? trim((string)$_POST['username']) : '';
    $password = isset($_POST['password']) ? (string)$_POST['password'] : '';
    // Reason: temporary hardcoded login for early access before real auth
    if ($username === 'admin' && $password === 'europony2025') {
        setcookie('europony_auth', '1', time() + 86400, COOKIEPATH, COOKIE_DOMAIN, is_ssl(), true);
        wp_safe_redirect(home_url('/panel'));
        exit;
    } else {
        $error = __('Nieprawidłowe dane logowania.', 'europony');
    }
}

get_header();
?>

<section class="hero">
  <div>
    <h1 class="headline">Europony – nowoczesny sklep opon z własnym stockiem i dropshippingiem</h1>
    <p class="subhead">Szybkie wdrożenie, integracje, pełna gotowość SEO i wizualny poziom premium.</p>
    <div style="display:flex;gap:12px;flex-wrap:wrap;">
      <a class="btn" href="<?php echo esc_url(home_url('/produkty')); ?>">🛒 Produkty (5% taniej!)</a>
      <a class="btn" href="#features">Poznaj możliwości</a>
      <a class="btn" style="background:linear-gradient(135deg,#a78bfa,#60a5fa)" href="mailto:hello@europony.borg.tools">Kontakt</a>
    </div>

    <div id="features" class="features">
      <div class="glass feature"><strong>Własny stock</strong><br/>Zarządzanie zapasami i cenami.</div>
      <div class="glass feature"><strong>Dropshipping</strong><br/>Automatyczne publikacje na kanałach.</div>
      <div class="glass feature"><strong>SEO-ready</strong><br/>Szybkie, semantyczne, indeksowalne.</div>
    </div>
  </div>
  <div>
    <div class="glass login-card">
      <h3>Dostęp do panelu</h3>
      <?php if ($error): ?>
        <div style="color:#fecaca; margin-bottom:8px;"><?php echo esc_html($error); ?></div>
      <?php endif; ?>
      <form method="post">
        <label for="username">Użytkownik</label>
        <input id="username" name="username" type="text" autocomplete="username" required />
        <label for="password">Hasło</label>
        <input id="password" name="password" type="password" autocomplete="current-password" required />
        <input type="hidden" name="europony_login" value="1" />
        <button type="submit">Zaloguj</button>
      </form>
      <div style="margin-top:8px;font-size:12px;color:#9fb0cf;">Demo: admin / europony2025</div>
    </div>
  </div>
</section>

<?php get_footer();

