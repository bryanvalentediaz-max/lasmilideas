/* CONFIGURACIÓN: lo único que hay que tocar para cambiar datos del sitio */
const CONFIG = {
  whatsapp: '584241406655',   // con código de país, solo números
  video: '',                  // p. ej. 'video/corporativo.mp4'. Al ponerlo, el botón pasa a "Ver Video Corporativo"
  linkedin: '',               // dirección completa; vacío = no se muestra
  youtube: ''
};
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
let en = false;
const T = (es, ing) => en ? ing : es;

/* Idioma */
const trad = $$('[data-en]').map(e => [e, e.innerHTML, e.dataset.en]);
function idioma(l) {
  en = l === 'en'; document.documentElement.lang = l;
  trad.forEach(([e, es, ing]) => { e.innerHTML = en ? ing : es; });
  $$('[data-l]').forEach(b => b.setAttribute('aria-pressed', b.dataset.l === l));
  if (CONFIG.video) $('#video').textContent = T('Ver Video Corporativo', 'Watch our video');
  $$('[aria-invalid=true]').forEach(validar);
  try { localStorage.setItem('idioma', l); } catch {}
}
$$('[data-l]').forEach(b => b.onclick = () => idioma(b.dataset.l));

/* Menú */
const nav = $('#nav'), menu = $('#menu'), sub = $('.sub'), bsub = $('.sub>button');
const abre = v => { nav.classList.toggle('ab', v); menu.setAttribute('aria-expanded', v); };
const abreSub = v => { sub.classList.toggle('ab', v); bsub.setAttribute('aria-expanded', v); };
menu.onclick = () => abre(!nav.classList.contains('ab'));
bsub.onclick = () => abreSub(!sub.classList.contains('ab'));
nav.addEventListener('click', e => { if (e.target.closest('a')) { abre(false); abreSub(false); } });
document.addEventListener('click', e => { if (!sub.contains(e.target)) abreSub(false); if (!e.target.closest('header')) abre(false); });
document.addEventListener('keydown', e => { if (e.key !== 'Escape') return; if (sub.classList.contains('ab')) { abreSub(false); bsub.focus(); } else if (nav.classList.contains('ab')) { abre(false); menu.focus(); } });
const enlaces = $$('#nav>a'), secs = enlaces.slice(1).map(a => $(a.getAttribute('href'))).concat($('#servicios')).sort((a, b) => a.offsetTop - b.offsetTop);
function marca() {
  let id = 'inicio'; for (const s of secs) if (s.getBoundingClientRect().top < innerHeight * .4) id = s.id;
  if (scrollY < 300) id = 'inicio';
  enlaces.forEach(a => { const on = a.getAttribute('href') === '#' + id; a.classList.toggle('on', on); on ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'); });
}
addEventListener('scroll', marca, { passive: true }); marca();

/* Fotos de portada */
const fotos = $$('.foto'), puntos = $$('.puntos div button'), pausa = $('#pausa'); let n = 0, reloj;
const ver = i => { n = i; fotos.forEach((f, j) => { f.classList.toggle('on', j === i); f.setAttribute('aria-hidden', j !== i); }); puntos.forEach((p, j) => p.setAttribute('aria-pressed', j === i)); };
const andar = v => { clearInterval(reloj); reloj = v ? setInterval(() => ver((n + 1) % fotos.length), 7000) : 0; pausa.setAttribute('aria-label', v ? 'Pausar fotos' : 'Reanudar fotos'); pausa.querySelector('path').setAttribute('d', v ? 'M4 2v10M10 2v10' : 'M4 2l7 5-7 5z'); };
puntos.forEach((p, i) => p.onclick = () => { ver(i); andar(false); });
pausa.onclick = () => andar(!reloj);
ver(0); andar(!matchMedia('(prefers-reduced-motion:reduce)').matches);

/* Video y redes: aparecen al completar CONFIG */
if (CONFIG.video) { const d = $('#dv'), v = d.querySelector('video'); $('#video').onclick = e => { e.preventDefault(); v.src = CONFIG.video; d.showModal(); v.play(); }; d.querySelector('button').onclick = () => d.close(); d.onclose = () => v.pause(); }
for (const r of ['linkedin', 'youtube']) if (CONFIG[r]) { const a = document.createElement('a'); a.href = CONFIG[r]; a.textContent = r === 'linkedin' ? 'LinkedIn' : 'YouTube'; $('#redes').append(a); }

/* Cotización por WhatsApp */
$$('[data-servicio]').forEach(a => a.addEventListener('click', () => { $('#servicio').value = a.dataset.servicio; }));
const form = $('#form'), campos = $$('#form [data-error]');
function validar(c) { const ok = c.checkValidity() && c.value.trim() !== ''; c.setAttribute('aria-invalid', !ok); $('#e-' + c.id).textContent = ok ? '' : en ? c.dataset.errorEn : c.dataset.error; return ok; }
campos.forEach(c => c.addEventListener('input', () => { if (c.getAttribute('aria-invalid') === 'true') validar(c); }));
form.addEventListener('submit', e => {
  e.preventDefault(); $('#estado').textContent = '';
  const mal = campos.filter(c => !validar(c)); if (mal.length) return mal[0].focus();
  const d = new FormData(form);
  const txt = ['Solicitud de cotización', `Servicio: ${d.get('servicio')}`, `Nombre: ${d.get('nombre')}`, `Correo: ${d.get('correo')}`, `Teléfono: ${d.get('telefono')}`, `Mensaje: ${d.get('mensaje')}`].join('\n');
  window.open(`https://wa.me/${CONFIG.whatsapp}?text=${encodeURIComponent(txt)}`, '_blank', 'noopener');
  $('#estado').textContent = T('Abrimos WhatsApp con su solicitud escrita. Pulse enviar allí para completarla.', 'We opened WhatsApp with your request written. Press send there to complete it.');
});
$('#anio').textContent = new Date().getFullYear();
let l = 'es'; try { l = localStorage.getItem('idioma') || 'es'; } catch {} idioma(l === 'en' ? 'en' : 'es');
