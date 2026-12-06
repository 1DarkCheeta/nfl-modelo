"""Compara el «Mejor prop» de cada partido con las lineas que la extension de Chrome capturo de Playdoit (solo presentacion: no toca el modelo).

La pagina no consulta Playdoit. La extension (carpeta extension_playdoit/) guarda en TU navegador las lineas que Playdoit ya te muestra y se las
entrega a esta pagina con window.postMessage; aqui solo se comparan numeros. Si la extension no esta instalada, no se muestra nada.
"""
CSS = """
.mprop .pp-bar{margin-top:var(--s3);display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2)}
.mprop .pp-n{flex:1 1 100%;font-size:var(--fs-12);color:var(--text-2)}
.mprop .pp-b{min-height:var(--touch);padding:0 var(--s4);border-radius:var(--r-pill);background:var(--surface);border:1px solid var(--border-strong);color:var(--text);font:inherit;font-size:var(--fs-14);font-weight:600;cursor:pointer}
.mprop .pp-b[aria-pressed=true]{background:var(--accent);color:var(--on-accent)}
.mprop .pp-c[hidden]{display:none}
.mprop .pp-c{display:flex;flex-direction:column;gap:2px}
.mprop .mp-pd{margin-top:var(--s2);padding-top:var(--s2);border-top:1px dashed var(--border-subtle);display:flex;flex-direction:column;gap:2px;font-size:var(--fs-14);color:var(--text-2)}
.mprop .mp-pd[hidden]{display:none}
.mprop .mp-pd .pd-t{font-size:var(--fs-12);font-weight:700;letter-spacing:.06em;text-transform:uppercase}
.mprop .mp-pd b{color:var(--text)}
"""

JS = r"""
<script>
(function(){
var D=null,SEG=6*3600*1000,SUF={jr:1,sr:1,ii:1,iii:1,iv:1,v:1};
function norm(s){return String(s==null?'':s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/\./g,'').replace(/[^a-z0-9 ]/g,' ').replace(/\s+/g,' ').trim();}
function toks(nombre){var s=String(nombre||'');if(s.indexOf(',')>0){var p=s.split(',');s=p[1]+' '+p[0];}return norm(s).split(' ').filter(function(t){return t&&!SUF[t];});}
/* el nombre del modelo ('Patrick Mahomes', 'A.J. Brown', 'P.Mahomes') debe aparecer en el texto de la linea ('patrick mahomes', 'mahomes patrick', 'p mahomes') */
function coincide(nombre,texto){var t=toks(nombre);if(!t.length)return false;var w=norm(texto).split(' '),ape=t[t.length-1],ini=t.length>1?t[0].charAt(0):'';
 if(w.indexOf(ape)<0)return false;
 if(t.every(function(x){return w.indexOf(x)>=0;}))return true;
 if(!ini)return true;
 for(var i=0;i<w.length;i++){if(w[i]===ape&&((w[i-1]&&w[i-1].charAt(0)===ini)||(w[i+1]&&w[i+1].charAt(0)===ini)))return true;}
 return false;}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function num(v){return (Math.round(v*10)/10).toString();}
function hace(t){var m=Math.round((Date.now()-t)/60000);return m<1?'hace menos de 1 min':m<90?'hace '+m+' min':'hace '+Math.round(m/60)+' h';}
/* mejor linea de Playdoit para un prop del modelo: la mas cercana a la linea que uso el modelo */
function buscar(items,mkt,nombre,linea){var c=(items||[]).filter(function(x){return x&&x.k===mkt&&typeof x.n==='string'&&coincide(nombre,x.n);});
 if(!c.length)return null;c.sort(function(a,b){return Math.abs(a.line-linea)-Math.abs(b.line-linea)||b.t-a.t;});return c[0];}
function texto(el,D){var mkt=el.dataset.pdMkt,nom=el.dataset.pdName,lado=el.dataset.pdLado,ln=parseFloat(el.dataset.pdLine),mu=parseFloat(el.dataset.pdMu);
 var tit='<span class="pd-t">Playdoit</span>';
 if(!D.items||!D.items.length)return tit+'<span>Aún no hay líneas capturadas. Abre en Playdoit los props de jugador de este partido con la extensión instalada.</span>';
 var it=buscar(D.items,mkt,nom,ln);
 if(!it)return tit+'<span>No aparece en lo que capturaste ('+hace(D.t)+'). Abre los props de este partido en Playdoit para que la extensión los lea.</span>';
 var over=lado==='Más de',px=over?it.over:it.under,viejo=(Date.now()-it.t)>SEG;
 var cuota=px?' a cuota <b>'+px.toFixed(2)+'</b>':' (sin cuota para este lado)';
 var cab='<span>Aparece: <b>'+esc(lado)+' '+num(it.line)+'</b>'+cuota+'. Capturado '+hace(it.t)+(viejo?'; es una captura vieja, vuelve a abrir Playdoit.':'.')+'</span>';
 if(Math.abs(it.line-ln)<0.01)return tit+cab+'<span>Es la misma línea que usó el modelo.</span>';
 var mismo=over?mu>it.line:mu<it.line;
 return tit+cab+'<span>La línea de Playdoit es distinta (el modelo usó '+num(ln)+' y proyecta '+num(mu)+'): '+(mismo?'la proyección sigue del mismo lado de esa línea.':'la proyección ya no queda de ese lado de la línea, no la tomes como la recomendación del modelo.')+'</span>'
  +(el.dataset.pdEvid?'<span>La cifra del historial ('+esc(el.dataset.pdEvid)+') se midió con la línea normal del jugador, no con la de Playdoit.</span>':'');}
function aplicar(){if(!D)return;[].slice.call(document.querySelectorAll('.pp-c[data-pd-mkt]')).forEach(function(el){var h=el.querySelector('.mp-pd');if(!h)return;
 var t=texto(el,D);if(h.getAttribute('data-k')!==t){h.setAttribute('data-k',t);h.innerHTML=t;}h.hidden=false;});}
/* ---------- boton «No está, dame otra»: recorre las opciones del modelo en orden y vuelve a la primera; el estado se guarda por partido ---------- */
var KP='nflmodelo.pp.',MEM={};
function leer(g){if(MEM[g])return MEM[g];var s={};try{s=JSON.parse(localStorage.getItem(KP+g))||{};}catch(e){}MEM[g]=s;return s;}
function guardar(g,s){MEM[g]=s;try{localStorage.setItem(KP+g,JSON.stringify(s));}catch(e){}}
function pintar(box){var g=box.dataset.pp,n=parseInt(box.dataset.ppN,10)||1,s=leer(g),i=Math.min(Math.max(parseInt(s.i,10)||0,0),n-1);
 [].slice.call(box.querySelectorAll('.pp-c')).forEach(function(c){c.hidden=(parseInt(c.dataset.i,10)!==i);});
 var ok=!!s.ok,b=box.querySelector('[data-pp-ok]'),nx=box.querySelector('[data-pp-next]'),st=box.querySelector('.pp-n');
 if(b){b.setAttribute('aria-pressed',ok?'true':'false');b.textContent=ok?'Confirmado en tu app (tocar para quitar)':'Está en mi app';}
 if(nx)nx.hidden=false;
 if(st)st.textContent=ok?('Marcaste la opción '+(i+1)+' de '+n+' como disponible en tu app.'):(s.vuelta?'Ya revisaste todas las opciones y volviste a la primera. ':'')+'Opción '+(i+1)+' de '+n+(n>1?'. Si no la encuentras en tu app, toca «No está, dame otra».':'. El modelo no tiene otra opción con respaldo en este partido.');}
function sincronizar(g){[].slice.call(document.querySelectorAll('.mprop[data-pp]')).forEach(function(b){if(b.dataset.pp===g)pintar(b);});}
function iniciar(){[].slice.call(document.querySelectorAll('.mprop[data-pp]')).forEach(function(b){if(!b.dataset.ppListo){b.dataset.ppListo='1';pintar(b);}});}
document.addEventListener('click',function(e){var ok=e.target.closest&&e.target.closest('[data-pp-ok]'),nx=e.target.closest&&e.target.closest('[data-pp-next]');if(!ok&&!nx)return;
 var box=e.target.closest('.mprop[data-pp]');if(!box)return;var g=box.dataset.pp,n=parseInt(box.dataset.ppN,10)||1,s=leer(g),i=parseInt(s.i,10)||0;
 if(ok){s=Object.assign({},s,{ok:!s.ok});}else{var j=(i+1)%n;s={i:j,ok:false,vuelta:j===0&&n>1};}
 guardar(g,s);sincronizar(g);pronto();});
var tm=null;function pronto(){clearTimeout(tm);tm=setTimeout(function(){iniciar();aplicar();},200);}
window.addEventListener('message',function(e){var d=e.data;if(e.source!==window||!d||d.src!=='nfl-modelo-ext'||d.type!=='lineas'||!Array.isArray(d.items))return;
 D={t:Number(d.t)||0,items:d.items.slice(0,8000).filter(function(x){return x&&typeof x.line==='number'&&isFinite(x.line)&&typeof x.k==='string';})};
 aplicar();});
window.__nflPd={coincide:coincide,buscar:buscar,texto:texto,iniciar:iniciar};
if(!window.__ppObs&&document.body){window.__ppObs=new MutationObserver(pronto);window.__ppObs.observe(document.body,{childList:true,subtree:true});}
iniciar();
try{window.postMessage({src:'nfl-modelo-page',type:'pedir'},'*');}catch(e){}
})();
</script>
"""
