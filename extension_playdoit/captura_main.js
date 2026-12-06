/* Corre dentro de la pagina de Playdoit. Solo ESCUCHA las respuestas que la propia pagina ya pide (fetch / XHR) y le pasa una copia
   al script puente de la extension. No hace ninguna peticion propia ni lee cookies, cabeceras o sesiones. */
(function () {
  'use strict';
  if (window.__nflModeloHook) return;
  window.__nflModeloHook = true;
  var MAX = 8 * 1024 * 1024;
  function avisar(url, texto) {
    try {
      if (!texto || texto.length > MAX) return;
      if (texto.indexOf('"markets"') < 0 && texto.indexOf('"odds"') < 0 && texto.indexOf('"selections"') < 0) return;
      window.postMessage({ src: 'nfl-modelo-main', url: String(url).split('?')[0].slice(0, 200), texto: texto }, '*');
    } catch (e) {}
  }
  var f0 = window.fetch;
  if (typeof f0 === 'function') {
    window.fetch = function () {
      var args = arguments;
      return f0.apply(this, args).then(function (r) {
        try { var c = r.clone(); c.text().then(function (t) { avisar(r.url || (args[0] && args[0].url) || args[0], t); }).catch(function () {}); } catch (e) {}
        return r;
      });
    };
  }
  var o0 = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (m, u) {
    this.__nflUrl = u;
    this.addEventListener('load', function () {
      try {
        var t = (this.responseType === '' || this.responseType === 'text') ? this.responseText : (this.responseType === 'json' ? JSON.stringify(this.response) : '');
        avisar(this.__nflUrl, t);
      } catch (e) {}
    });
    return o0.apply(this, arguments);
  };
})();
