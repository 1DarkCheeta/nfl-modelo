/* Corre solo en la pagina de tu modelo (1darkcheeta.github.io/nfl-modelo). Le entrega a la pagina las lineas guardadas; la pagina las compara con el «Mejor prop». */
(function () {
  'use strict';
  function enviar() {
    chrome.storage.local.get(['lineas'], function (r) {
      var l = r.lineas || { t: 0, items: [] };
      window.postMessage({ src: 'nfl-modelo-ext', type: 'lineas', version: 1, instalada: true, t: l.t || 0, items: l.items || [] }, '*');
    });
  }
  window.addEventListener('message', function (e) {
    if (e.source === window && e.data && e.data.src === 'nfl-modelo-page' && e.data.type === 'pedir') enviar();
  });
  chrome.storage.onChanged.addListener(function (c, area) { if (area === 'local' && c.lineas) enviar(); });
  enviar();
})();
