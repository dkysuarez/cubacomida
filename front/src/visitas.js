// Cuenta visitas con Umami, sin cookies. Solo en el sitio público, y si no carga, la página sigue igual.
// No manda lo que la gente escribe en el buscador ni el mensaje de WhatsApp.
const SITIO = 'cubacomida.github.io', ID = 'deb9c2b7-58b5-4c1c-861e-1c135afd1c35';

// En los productos, el nombre va en la dirección: /x/propersa/10122/pollo-paquete-10lb
const ruta = t => { const r = location.hash.slice(1).split('?')[0] || '/'; return r.startsWith('/x/') ? r + '/' + t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) : r };

export function contarVisitas(titulo, vendedor) {
  if (location.hostname !== SITIO) return;
  const ver = () => setTimeout(() => window.umami?.track(p => ({ ...p, url: ruta(titulo()), title: titulo() })), 400);
  const s = Object.assign(document.createElement('script'), { async: true, src: 'https://cloud.umami.is/script.js', onload: ver });
  s.dataset.websiteId = ID; s.dataset.autoTrack = 'false';
  document.head.append(s);
  addEventListener('hashchange', ver);
  addEventListener('click', e => {
    const a = e.target.closest?.('a[target=_blank],a[href^="tel:"]'), h = a?.getAttribute('href');
    if (!h) return;
    const ficha = a.closest('.tarjeta,.vendedores>li')?.querySelector('a[href^="#/x/"],a[href^="#/v/"]')?.getAttribute('href') || location.hash;
    window.umami?.track(h.startsWith('tel:') ? 'Llamar' : h.startsWith('https://wa.me/') ? 'Escribir por WhatsApp' : 'Ver oferta', { vendedor: vendedor(decodeURIComponent(ficha.split('/')[2] || '')) });
  }, true);
}
