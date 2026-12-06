/* Convierte las respuestas JSON que Playdoit (motor Altenar) ya manda a tu navegador en una lista simple de líneas de props de jugador NFL.
   Es tolerante: no depende de nombres exactos de campos. Si Playdoit cambia el formato, el popup muestra un diagnóstico para ajustarlo.
   Solo lee números y nombres de mercados; no toca sesiones, cookies ni datos de tu cuenta. */
(function (root) {
  'use strict';
  function norm(s) {
    return String(s == null ? '' : s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }
  var YARD = /(yardas?|yards?|yds)/;
  /* mercado -> codigo del modelo (pass_yds, pass_cmp, rush_yds, rush_att, rec_yds) o 'rec' (recepciones, solo informativo). Combinados (pase + carrera...) -> null */
  function clasificar(nombre) {
    var t = norm(nombre), hit = {};
    if (/(pases?\s+complet|completions?)/.test(t)) hit.pass_cmp = 1;
    if (YARD.test(t)) {
      if (/(pase|pasing|passing|aereas?)/.test(t)) hit.pass_yds = 1;
      if (/(tierra|carrera|rush|acarreo|terrestre)/.test(t)) hit.rush_yds = 1;
      if (/(recepci|recibid|receiving|receptor)/.test(t)) hit.rec_yds = 1;
    } else {
      if (/(acarreos|intentos de (carrera|acarreo)|carries|rush(ing)? attempts)/.test(t)) hit.rush_att = 1;
      if (/(recepciones|receptions)/.test(t)) hit.rec = 1;
    }
    var k = Object.keys(hit);
    return k.length === 1 ? k[0] : null;
  }
  function lado(nombre) {
    var t = ' ' + norm(nombre).trim() + ' ';
    if (/\s(mas de|mas|over)\s/.test(t) || /^\s*o\s*\d/.test(t)) return 'over';
    if (/\s(menos de|menos|under)\s/.test(t) || /^\s*u\s*\d/.test(t)) return 'under';
    return null;
  }
  function numeros(s) {
    var m = String(s == null ? '' : s).match(/\d+(?:[.,]\d+)?/g) || [];
    return m.map(function (x) { return parseFloat(x.replace(',', '.')); });
  }
  function lineaDe() {
    for (var i = 0; i < arguments.length; i++) {
      var v = arguments[i];
      if (v == null || v === '') continue;
      var n = typeof v === 'number' ? v : parseFloat(String(v).replace(',', '.'));
      if (isFinite(n)) return n;
    }
    return null;
  }
  function lineaDeNombre(nombre) {
    var ns = numeros(nombre), dec = String(nombre).match(/\d+[.,]5\b|\d+[.,]\d+/);
    if (dec) return parseFloat(dec[0].replace(',', '.'));
    return ns.length ? ns[ns.length - 1] : null;
  }
  function precioDe(o) {
    var p = [o.price, o.odds, o.odd, o.coefficient, o.value, o.decimalOdds].map(function (v) { return typeof v === 'number' ? v : parseFloat(v); });
    for (var i = 0; i < p.length; i++) if (isFinite(p[i]) && p[i] > 1) return p[i];
    return null;
  }
  function aplanar(a, out) {
    if (Array.isArray(a)) a.forEach(function (x) { aplanar(x, out); }); else if (a != null) out.push(a);
    return out;
  }
  function recolectar(o, ctx, prof) {
    if (!o || typeof o !== 'object' || prof > 9) return;
    if (Array.isArray(o)) { o.forEach(function (x) { recolectar(x, ctx, prof + 1); }); return; }
    var ev = ctx.ev;
    if (typeof o.name === 'string' && (Array.isArray(o.markets) || Array.isArray(o.competitors))) ev = o.name;
    if (Array.isArray(o.markets)) o.markets.forEach(function (m) { ctx.markets.push({ m: m, ev: ev }); });
    if (Array.isArray(o.odds)) o.odds.forEach(function (x) { ctx.odds.push(x); });
    Object.keys(o).forEach(function (k) {
      if (k === 'markets' || k === 'odds') return;
      var sub = Object.assign({}, ctx, { ev: ev });
      recolectar(o[k], sub, prof + 1);
    });
  }
  /* json -> {items:[{k,line,over,under,n,ev,t}], diag:{...}} */
  function parse(json, ahora) {
    var ctx = { markets: [], odds: [], ev: '' };
    recolectar(json, ctx, 0);
    var porId = {}, porMercado = {};
    ctx.odds.forEach(function (o) {
      if (!o || typeof o !== 'object') return;
      if (o.id != null) porId[o.id] = o;
      if (o.marketId != null) (porMercado[o.marketId] = porMercado[o.marketId] || []).push(o);
    });
    var items = {}, nombres = {}, sinClasificar = {}, campos = null;
    ctx.markets.forEach(function (rec) {
      var m = rec.m;
      if (!m || typeof m !== 'object') return;
      var mn = m.name || m.marketName || m.title || '';
      if (typeof mn !== 'string') return;
      if (!campos) campos = { mercado: Object.keys(m).slice(0, 25) };
      var stat = clasificar(mn);
      if (!stat) {
        if (/(yard|yarda|recep|pase|acarreo|carrera|touchdown|jugador|player)/.test(norm(mn)) && Object.keys(sinClasificar).length < 25) sinClasificar[mn.slice(0, 90)] = 1;
        return;
      }
      if (Object.keys(nombres).length < 25) nombres[mn.slice(0, 90)] = stat;
      var odds = aplanar([m.odds, m.outcomes, m.selections], []);
      var ids = aplanar([m.desktopOddIds, m.oddIds, m.oddsIds, m.mobileOddIds], []);
      ids.forEach(function (id) { if (porId[id]) odds.push(porId[id]); });
      if (m.id != null && porMercado[m.id]) odds = odds.concat(porMercado[m.id]);
      var vistos = {}, lineas = {};
      odds.forEach(function (o) {
        if (!o || typeof o !== 'object' || (o.id != null && vistos[o.id])) return;
        if (o.id != null) vistos[o.id] = 1;
        if (campos && !campos.cuota) campos.cuota = Object.keys(o).slice(0, 25);
        var on = typeof o.name === 'string' ? o.name : (typeof o.label === 'string' ? o.label : '');
        var l = lado(on), pr = precioDe(o);
        if (!l || !pr) return;
        var ln = lineaDe(o.sv, o.line, o.handicap, o.specialValue, m.sv, m.line, m.handicap, m.specialValue);
        if (ln == null) ln = lineaDeNombre(on);
        if (ln == null) return;
        var key = String(ln);
        var r = lineas[key] = lineas[key] || { k: stat, line: ln, over: null, under: null, txt: [] };
        r[l] = pr;
        if (on) r.txt.push(on);
      });
      Object.keys(lineas).forEach(function (key) {
        var r = lineas[key];
        var txt = norm([mn, r.txt.join(' ')].join(' ')).replace(/\./g, '').replace(/[^a-z0-9 ]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 220);
        items[r.k + '|' + r.line + '|' + txt] = { k: r.k, line: r.line, over: r.over, under: r.under, n: txt, ev: String(rec.ev || '').slice(0, 80), t: ahora || Date.now() };
      });
    });
    return {
      items: Object.keys(items).map(function (k) { return items[k]; }),
      diag: { mercadosVistos: ctx.markets.length, cuotasVistas: ctx.odds.length, reconocidos: nombres, sinClasificar: Object.keys(sinClasificar), campos: campos }
    };
  }
  var API = { parse: parse, clasificar: clasificar, norm: norm };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.NFLParser = API;
})(typeof self !== 'undefined' ? self : this);
