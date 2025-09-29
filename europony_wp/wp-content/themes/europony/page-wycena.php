<?php
/**
 * Template Name: Wyceniarka Opon
 */

if (!defined('ABSPATH')) {
    exit;
}

europony_require_auth();

get_header();
?>
<section class="container pricing-grid">
  <div class="pricing-intro">
    <h1 class="headline">Automatyczna wycena partii opon</h1>
    <p class="subhead">Wgraj arkusz CSV i pobierz plik z rekomendowanymi cenami oraz informacją o rekordach, których nie udało się przetworzyć.</p>
    <ol class="pricing-steps">
      <li>Przygotuj plik CSV z kolumnami <strong>EAN</strong>, <strong>brand</strong>, <strong>purchase_price</strong>, opcjonalnie <strong>model</strong>, <strong>size</strong>, <strong>production_year</strong>, <strong>quantity</strong>, <strong>season</strong>.</li>
      <li>Wgraj plik poniżej. System prześle go do silnika wyceny i zwróci wyniki.</li>
      <li>Pobierz uzupełnione CSV lub pracuj bezpośrednio na tabeli wyników.</li>
    </ol>
  </div>
  <div class="pricing-card glass">
    <form id="pricing-upload-form" class="pricing-form" enctype="multipart/form-data">
      <label for="pricing-file" class="pricing-label">Wybierz plik CSV</label>
      <input id="pricing-file" name="pricing-file" type="file" accept=".csv" required />
      <p class="pricing-hint">Obsługiwane pliki: CSV UTF-8 (maks. 10MB). Każdy rekord bez EAN zostanie oznaczony jako błąd.</p>
      <button type="submit" class="btn">Wyceń plik</button>
    </form>
    <p id="pricing-message" class="pricing-message is-hidden" data-type="info"></p>
    <div id="pricing-warnings" class="pricing-warnings is-hidden" aria-live="polite"></div>
    <div class="pricing-actions">
      <button id="pricing-download" type="button" class="btn is-hidden">Pobierz CSV z wynikami</button>
    </div>
  </div>
</section>
<section class="container">
  <div id="pricing-results" class="pricing-results glass is-hidden">
    <div class="pricing-results__header">
      <h2>Wyniki wyceny</h2>
      <p>Wiersze oznaczone statusem <span class="status-badge status-error">Błąd</span> zawierają powód w kolumnie „Powód”.</p>
    </div>
    <div class="pricing-table-wrapper">
      <table class="pricing-table">
        <thead>
          <tr>
            <th>EAN</th>
            <th>Marka</th>
            <th>Model</th>
            <th>Rozmiar</th>
            <th>Cena zakupu</th>
            <th>Cena sugerowana</th>
            <th>Marża</th>
            <th>Marża %</th>
            <th>Status</th>
            <th>Powód</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>
</section>
<?php get_footer(); ?>
