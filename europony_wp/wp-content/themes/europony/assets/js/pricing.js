(function () {
  const settings = window.europonyPricing || {};
  const apiBase = (settings.apiBase || '').replace(/\/$/, '');
  const strings = settings.strings || {};

  function ready(fn) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', fn);
    } else {
      fn();
    }
  }

  ready(() => {
    const form = document.getElementById('pricing-upload-form');
    if (!form) {
      return;
    }

    const fileInput = document.getElementById('pricing-file');
    const messageEl = document.getElementById('pricing-message');
    const warningsEl = document.getElementById('pricing-warnings');
    const resultsBox = document.getElementById('pricing-results');
    const resultsTableBody = resultsBox ? resultsBox.querySelector('tbody') : null;
    const downloadBtn = document.getElementById('pricing-download');

    let currentUploadId = null;

    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!fileInput || !fileInput.files.length) {
        setMessage(strings.noFile || 'Wybierz plik CSV przed wysłaniem.', 'error');
        return;
      }
      if (!apiBase) {
        setMessage('Brak konfiguracji API. Skontaktuj się z administratorem.', 'error');
        return;
      }

      setMessage(strings.processing || 'Przetwarzanie pliku…', 'info');
      setLoading(true);
      toggleWarnings([]);
      toggleResults(false);
      toggleDownload(false);
      currentUploadId = null;

      const formData = new FormData();
      formData.append('file', fileInput.files[0]);

      try {
        const uploadResponse = await fetch(`${apiBase}/upload/`, {
          method: 'POST',
          body: formData,
        });

        if (!uploadResponse.ok) {
          throw new Error(`Upload failed with status ${uploadResponse.status}`);
        }

        const payload = await uploadResponse.json();
        currentUploadId = payload.upload_id || null;

        toggleWarnings(payload.warnings || []);

        if (payload.errors && payload.errors.length) {
          setMessage(payload.errors.join(', '), 'error');
        } else {
          setMessage(strings.success || 'Plik przetworzony pomyślnie.', 'success');
        }

        if (currentUploadId) {
          await fetchAndRenderResults(currentUploadId);
          toggleDownload(true);
        }
      } catch (error) {
        console.error(error);
        setMessage(strings.error || 'Nie udało się przetworzyć pliku. Spróbuj ponownie.', 'error');
      } finally {
        setLoading(false);
      }
    });

    if (downloadBtn) {
      downloadBtn.addEventListener('click', async (event) => {
        event.preventDefault();
        if (!currentUploadId || !apiBase) {
          return;
        }
        try {
          const response = await fetch(`${apiBase}/export/csv?upload_id=${encodeURIComponent(currentUploadId)}`);
          if (!response.ok) {
            throw new Error('Download failed');
          }
          const blob = await response.blob();
          const url = window.URL.createObjectURL(blob);
          const element = document.createElement('a');
          element.href = url;
          element.download = `wycena_${currentUploadId}.csv`;
          document.body.appendChild(element);
          element.click();
          element.remove();
          window.URL.revokeObjectURL(url);
        } catch (error) {
          console.error(error);
          setMessage('Nie udało się pobrać pliku CSV.', 'error');
        }
      });
    }

    async function fetchAndRenderResults(uploadId) {
      const response = await fetch(`${apiBase}/upload/${encodeURIComponent(uploadId)}/results`);
      if (!response.ok) {
        throw new Error('Failed to fetch results');
      }
      const rows = await response.json();
      renderResults(Array.isArray(rows) ? rows : []);
    }

    function renderResults(rows) {
      if (!resultsTableBody || !resultsBox) {
        return;
      }
      resultsTableBody.innerHTML = '';
      rows.forEach((row) => {
        const tr = document.createElement('tr');
        const cells = [
          row.ean || '—',
          row.brand || '—',
          row.model || '—',
          row.size || '—',
          formatCurrency(row.purchasePrice),
          formatCurrency(row.suggestedPrice),
          formatCurrency(row.margin),
          formatPercent(row.marginPercent),
          renderStatusCell(row.status),
          row.reason || '—',
        ];
        cells.forEach((value, index) => {
          const td = document.createElement('td');
          if (index === 8) {
            td.innerHTML = value;
          } else {
            td.textContent = value;
          }
          tr.appendChild(td);
        });
        resultsTableBody.appendChild(tr);
      });
      toggleResults(true);
    }

    function formatCurrency(value) {
      if (value === null || value === undefined || value === '') {
        return '—';
      }
      const number = Number(value);
      if (Number.isNaN(number)) {
        return '—';
      }
      return `${number.toFixed(2)} PLN`;
    }

    function formatPercent(value) {
      if (value === null || value === undefined || value === '') {
        return '—';
      }
      const number = Number(value);
      if (Number.isNaN(number)) {
        return '—';
      }
      return `${number.toFixed(1)}%`;
    }

    function renderStatusCell(status) {
      const labels = {
        matched: 'Dopasowana',
        similar: 'Podobna',
        not_found: 'Brak dopasowania',
        error: 'Błąd',
      };
      const safeStatus = status && labels[status] ? status : 'error';
      const label = labels[safeStatus] || status || '—';
      return `<span class="status-badge status-${safeStatus}">${label}</span>`;
    }

    function toggleWarnings(list) {
      if (!warningsEl) {
        return;
      }
      warningsEl.innerHTML = '';
      if (!list || !list.length) {
        warningsEl.classList.add('is-hidden');
        return;
      }
      const ul = document.createElement('ul');
      list.forEach((item) => {
        const li = document.createElement('li');
        li.textContent = item;
        ul.appendChild(li);
      });
      warningsEl.appendChild(ul);
      warningsEl.classList.remove('is-hidden');
    }

    function toggleResults(visible) {
      if (!resultsBox) {
        return;
      }
      resultsBox.classList.toggle('is-hidden', !visible);
    }

    function toggleDownload(visible) {
      if (!downloadBtn) {
        return;
      }
      downloadBtn.classList.toggle('is-hidden', !visible);
    }

    function setMessage(text, type) {
      if (!messageEl) {
        return;
      }
      if (!text) {
        messageEl.textContent = '';
        messageEl.classList.add('is-hidden');
        return;
      }
      messageEl.textContent = text;
      messageEl.dataset.type = type || 'info';
      messageEl.classList.remove('is-hidden');
    }

    function setLoading(isLoading) {
      const submitButton = form.querySelector('button[type="submit"]');
      if (submitButton) {
        submitButton.disabled = isLoading;
      }
      form.classList.toggle('is-loading', Boolean(isLoading));
    }
  });
})();
