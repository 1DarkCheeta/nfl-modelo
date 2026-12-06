(function () {
  var NOM = { pass_yds: 'Yardas por pase', pass_cmp: 'Pases completos', rush_yds: 'Yardas por tierra', rush_att: 'Acarreos', rec_yds: 'Yardas de recepción', rec: 'Recepciones' };
  function hace(t) {
    if (!t) return 'nunca';
    var m = Math.round((Date.now() - t) / 60000);
    return m < 1 ? 'hace menos de 1 min' : m < 90 ? 'hace ' + m + ' min' : 'hace ' + Math.round(m / 60) + ' h';
  }
  function pinta() {
    chrome.storage.local.get(['lineas', 'diag'], function (r) {
      var it = (r.lineas && r.lineas.items) || [], d = r.diag || {}, c = {};
      it.forEach(function (x) { c[x.k] = (c[x.k] || 0) + 1; });
      var el = document.getElementById('estado');
      el.textContent = '';
      function p(t) { var e = document.createElement('p'); e.textContent = t; el.appendChild(e); }
      p('Líneas de jugador guardadas: ' + it.length);
      Object.keys(c).forEach(function (k) { p('· ' + (NOM[k] || k) + ': ' + c[k]); });
      p('Respuestas de Playdoit leídas: ' + (d.respuestas || 0) + ' (última ' + hace(d.ultimaHora) + ')');
      if ((d.respuestas || 0) > 0 && !it.length) p('Se leyeron respuestas pero ninguna línea de jugador NFL: abre los props del partido en Playdoit o copia el diagnóstico.');
      if (!(d.respuestas || 0)) p('Aún no se ha leído nada: abre Playdoit y entra a los props de jugador de un partido de NFL.');
    });
  }
  document.getElementById('borrar').onclick = function () {
    chrome.storage.local.remove(['lineas', 'diag'], function () { document.getElementById('msg').textContent = 'Capturas borradas.'; pinta(); });
  };
  document.getElementById('copiar').onclick = function () {
    chrome.storage.local.get(['lineas', 'diag'], function (r) {
      var it = (r.lineas && r.lineas.items) || [];
      var txt = JSON.stringify({ diag: r.diag || {}, ejemplo: it.slice(0, 6) }, null, 1);
      navigator.clipboard.writeText(txt).then(function () { document.getElementById('msg').textContent = 'Diagnóstico copiado. Pégalo en el chat.'; },
        function () { document.getElementById('msg').textContent = 'No pude copiar.'; });
    });
  };
  pinta();
})();
