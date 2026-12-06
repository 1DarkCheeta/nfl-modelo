/* Mundo aislado de la extension: recibe lo que copio captura_main.js, lo convierte con parser.js y lo guarda en chrome.storage.local. */
(function () {
  'use strict';
  var DIAS = 3 * 24 * 3600 * 1000, MAXITEMS = 6000;
  var cache = null, cargando = null, pendiente = null;
  /* una sola carga: si llegan dos respuestas a la vez, ambas esperan la misma lectura (antes la segunda pisaba a la primera) */
  function cargar(cb) {
    if (cache) return cb();
    if (!cargando) {
      cargando = [];
      chrome.storage.local.get(['lineas', 'diag'], function (r) {
        cache = { lineas: (r.lineas && r.lineas.items) || [], diag: r.diag || {} };
        var cola = cargando; cargando = null;
        cola.forEach(function (f) { f(); });
      });
    }
    cargando.push(cb);
  }
  function guardar() {
    if (pendiente) return;
    pendiente = setTimeout(function () {
      pendiente = null;
      var ahora = Date.now();
      cache.lineas = cache.lineas.filter(function (x) { return ahora - x.t < DIAS; }).slice(-MAXITEMS);
      chrome.storage.local.set({ lineas: { t: ahora, items: cache.lineas }, diag: cache.diag });
    }, 600);
  }
  window.addEventListener('message', function (e) {
    if (e.source !== window || !e.data || e.data.src !== 'nfl-modelo-main' || typeof e.data.texto !== 'string') return;
    var json;
    try { json = JSON.parse(e.data.texto); } catch (x) { return; }
    var res = NFLParser.parse(json, Date.now());
    cargar(function () {
      var d = cache.diag;
      d.respuestas = (d.respuestas || 0) + 1;
      d.ultimaUrl = e.data.url;
      d.ultimo = res.diag;
      d.ultimaHora = Date.now();
      if (!res.items.length) { guardar(); return; }
      var idx = {};
      cache.lineas.forEach(function (x, i) { idx[x.k + '|' + x.line + '|' + x.n] = i; });
      res.items.forEach(function (it) {
        var key = it.k + '|' + it.line + '|' + it.n;
        if (idx[key] != null) cache.lineas[idx[key]] = it; else { idx[key] = cache.lineas.length; cache.lineas.push(it); }
      });
      guardar();
    });
  });
})();
